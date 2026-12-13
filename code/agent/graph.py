"""9-Node LangGraph Marketing Budget Allocation Agent."""

import json
from typing import Any, Callable, Dict, List, Optional

from langgraph.graph import END, StateGraph
from providers.gemini import ProviderQuotaExhausted, get_gemini_provider

from agent.output_formatter import format_decision_row
from agent.state import APICallBudgetExceeded, AgentState
from tools.creative_analyzer import analyze_creative
from tools.metrics import compare_ab_arms, compute_ad_scope_metrics
from tools.retrieval import get_request_context, retrieve_full_case_bundle


def _trace_update(state: AgentState, node: str, details: Dict[str, Any], updates: Dict[str, Any]) -> Dict[str, Any]:
    """Append a structured node record without storing prompts, headers, or credentials."""
    events = list(state.trace_events)
    events.append({"node": node, "details": details})
    return {**updates, "trace_events": events}


def _record_usage(totals: Dict[str, int], record: Dict[str, Any]) -> Dict[str, int]:
    updated = dict(totals)
    calls = record.get("calls") or 0
    updated["calls"] = updated.get("calls", 0) + int(calls)
    for name in ("input_tokens", "output_tokens"):
        value = record.get(name)
        unavailable_key = f"{name}_unavailable_calls"
        if value is None:
            updated[unavailable_key] = updated.get(unavailable_key, 0) + int(calls)
        else:
            updated[name] = updated.get(name, 0) + int(value)
    return updated


def _secondary_is_verified(metric: Optional[Dict[str, Any]], request: Dict[str, Any]) -> bool:
    """A requested secondary constraint is fundable only with a confirmed passing value."""
    if not request.get("secondary_metric"):
        return True
    if metric is None:
        return False
    secondary = metric.get("secondary") or {}
    return secondary.get("status") == "confirmed" and secondary.get("value") is not None and secondary.get("meets_limit") is True


def build_agent_graph(
    llm_caller: Optional[Callable[[str, Dict[str, Any]], Dict[str, Any]]] = None,
    vision_client: Optional[Any] = None,
):
    """Compile and return the 9-node LangGraph StateGraph."""

    def request_understanding(state: AgentState) -> Dict[str, Any]:
        ctx = get_request_context(state.case_id, sample=state.sample)
        updates = {
            "request": ctx["request"],
            "campaign_brief": ctx["campaign_brief"],
            "evidence_refs": [ctx["evidence_ref"]],
        }
        req = ctx["request"]
        return _trace_update(state, "request_understanding", {
            "case_id": state.case_id,
            "campaign_id": req.get("campaign_id"),
            "as_of": req.get("as_of"),
        }, updates)

    def evidence_retrieval(state: AgentState) -> Dict[str, Any]:
        bundle = retrieve_full_case_bundle(state.case_id, sample=state.sample)
        return _trace_update(state, "evidence_retrieval", {
            "scope_count": len(bundle.get("scopes", [])),
            "delivery_count": len(bundle.get("deliveries", [])),
            "outcome_report_count": len(bundle.get("outcomes", [])),
            "secondary_report_count": len(bundle.get("secondary_reports", [])),
            "ad_count": len(bundle.get("ads", [])),
        }, {"bundle": bundle})

    def performance_analysis(state: AgentState) -> Dict[str, Any]:
        res = compute_ad_scope_metrics(state.bundle)
        refs = list(state.evidence_refs) + res["evidence_refs"]
        return _trace_update(state, "performance_analysis", {
            "metrics": res["metrics"], "evidence_refs": res["evidence_refs"],
        }, {"computed_metrics": res["metrics"], "evidence_refs": refs})

    def creative_analysis(state: AgentState) -> Dict[str, Any]:
        ads = state.bundle.get("ads", [])
        video_segs = state.bundle.get("video_segments", [])
        analyses: List[Dict[str, Any]] = []
        refs = list(state.evidence_refs)
        usage_records = list(state.usage_records)
        token_usage = dict(state.token_usage)
        # Analyze client ads (up to 5 per case to control token usage)
        client_ads = [a for a in ads if a.get("ad_source") != "peer"][:5]
        for ad in client_ads:
            res = analyze_creative(
                ad=ad,
                campaign_brief=state.campaign_brief,
                video_segments=video_segs,
                client=vision_client,
                use_cache=True,
            )
            analysis = res.to_dict()
            analyses.append(analysis)
            if res.usage is not None:
                record = {
                    "call_type": "vision",
                    "provider": res.provider or "gemini",
                    "model": res.model,
                    "analysis_source": res.analysis_source,
                    **res.usage,
                }
                usage_records.append(record)
                token_usage = _record_usage(token_usage, record)
            if res.evidence_ref:
                refs.append(res.evidence_ref)
        return _trace_update(state, "creative_analysis", {"analyses": analyses}, {
            "creative_analyses": analyses,
            "evidence_refs": refs,
            "usage_records": usage_records,
            "token_usage": token_usage,
        })

    def ad_comparison(state: AgentState) -> Dict[str, Any]:
        comps = compare_ab_arms(state.bundle)
        return _trace_update(state, "ad_comparison", {"comparisons": comps}, {"ab_comparisons": comps})

    def _default_llm_allocate(prompt: str, context: Dict[str, Any]) -> Dict[str, Any]:
        provider = get_gemini_provider(model_env="LLM_MODEL")
        return provider.generate_text(prompt)

    def budget_allocation(state: AgentState) -> Dict[str, Any]:
        budget = float(state.request.get("budget_usd") or 0.0)
        eligible_scopes = {s["scope_id"]: s for s in state.bundle.get("scopes", []) if s.get("eligible") == 1}
        valid_candidates = [
            m for m in state.computed_metrics
            if m["scope_id"] in eligible_scopes
            and m["primary"]["status"] == "confirmed"
            and (m["primary"].get("value") is not None)
            and _secondary_is_verified(m, state.request)
        ]

        prompt = json.dumps({
            "question": state.request.get("question"),
            "budget_usd": budget,
            "objective": state.request.get("objective"),
            "secondary_limit": {
                "metric": state.request.get("secondary_metric"),
                "operator": state.request.get("secondary_operator"),
                "limit_pct": state.request.get("secondary_limit_pct"),
            },
            "candidates": valid_candidates,
            "ab_comparisons": state.ab_comparisons,
            "creative_analyses": state.creative_analyses,
            "instructions": (
                "Return JSON with keys: allocations (list of {ad_variant_id, scope: {scope_id}, allocation_usd}), "
                "creative_recommendations (list), comparisons (list), rationale (str). "
                "Do not exceed budget_usd. Leave unsupported budget unallocated."
            ),
        })

        caller = llm_caller or _default_llm_allocate
        usage = dict(state.token_usage)
        usage_records = list(state.usage_records)
        try:
            out = caller(prompt, {"state": state})
            u = out.pop("_usage", None)
            provider_name = out.pop("_provider", None)
            model_name = out.pop("_model", None)
            analysis_source = out.pop("_analysis_source", None)
            if u:
                record = {
                    "call_type": "text",
                    "provider": provider_name or "unknown",
                    "model": model_name,
                    "analysis_source": analysis_source or "unknown",
                    **u,
                }
                usage_records.append(record)
                usage = _record_usage(usage, record)
            allocations = out.get("allocations", [])
            creative_recs = out.get("creative_recommendations", [])
            comps_out = out.get("comparisons", [])
            rationale = out.get("rationale", "")
        except (ProviderQuotaExhausted, APICallBudgetExceeded):
            raise
        except Exception:
            # Deterministic fallback if LLM is unavailable
            allocations = []
            if valid_candidates and budget > 0:
                best = sorted(valid_candidates, key=lambda x: x["primary"]["value"] or 1e9)[0]
                cap = eligible_scopes[best["scope_id"]].get("max_spend_usd")
                amt = min(budget, float(cap)) if cap is not None else budget
                allocations.append({
                    "ad_variant_id": best["ad_variant_id"],
                    "scope": {"scope_id": best["scope_id"]},
                    "allocation_usd": round(amt, 2),
                })
            creative_recs = []
            comps_out = []
            rationale = (
                "DETERMINISTIC FALLBACK (Gemini unavailable): allocated to best confirmed eligible placement within secondary limits; "
                "remaining budget left unallocated due to missing/pending evidence or caps."
            )

        total_alloc = sum(float(a.get("allocation_usd") or 0.0) for a in allocations)
        unallocated = round(max(0.0, budget - total_alloc), 2)
        updates = {
            "allocations": allocations,
            "unallocated_budget_usd": unallocated,
            "creative_recommendations": creative_recs,
            "comparisons_output": comps_out,
            "rationale": rationale,
            "token_usage": usage,
            "usage_records": usage_records,
        }
        return _trace_update(state, "budget_allocation", {
            "allocations": allocations,
            "unallocated_budget_usd": unallocated,
            "rationale": rationale,
            "usage_records": usage_records,
        }, updates)

    def constraint_validation(state: AgentState) -> Dict[str, Any]:
        errors: List[str] = []
        budget = float(state.request.get("budget_usd") or 0.0)
        scopes_map = {s["scope_id"]: s for s in state.bundle.get("scopes", [])}
        limits_map = {(l["ad_id"], l["scope_id"]): l for l in state.bundle.get("ad_limits", [])}
        metrics_map = {(m["ad_variant_id"], m["scope_id"]): m for m in state.computed_metrics}

        total_alloc = 0.0
        for a in state.allocations:
            ad_id = a.get("ad_variant_id")
            scope_id = (a.get("scope") or {}).get("scope_id")
            amt = float(a.get("allocation_usd") or 0.0)
            total_alloc += amt

            if amt < 0:
                errors.append(f"Negative allocation for {ad_id}/{scope_id}")
            sc = scopes_map.get(scope_id)
            if not sc or sc.get("eligible") != 1:
                errors.append(f"Ineligible scope {scope_id}")
            elif sc.get("max_spend_usd") is not None and amt > float(sc["max_spend_usd"]) + 1e-6:
                errors.append(f"Exceeds scope max_spend_usd for {scope_id}")

            lim = limits_map.get((ad_id, scope_id))
            if lim and lim.get("max_spend_usd") is not None and amt > float(lim["max_spend_usd"]) + 1e-6:
                errors.append(f"Exceeds ad_limit max_spend_usd for {ad_id}/{scope_id}")

            met = metrics_map.get((ad_id, scope_id))
            if not met or met.get("primary", {}).get("status") != "confirmed" or met.get("primary", {}).get("value") is None:
                errors.append(f"Primary metric is not confirmed for {ad_id}/{scope_id}")
            elif not _secondary_is_verified(met, state.request):
                errors.append(f"Secondary limit is not verified for {ad_id}/{scope_id}")

        if total_alloc > budget + 1e-6:
            errors.append(f"Total allocation {total_alloc} exceeds budget {budget}")

        return _trace_update(state, "constraint_validation", {"validation_errors": errors}, {"validation_errors": errors})

    def revision(state: AgentState) -> Dict[str, Any]:
        budget = float(state.request.get("budget_usd") or 0.0)
        scopes_map = {s["scope_id"]: s for s in state.bundle.get("scopes", [])}
        limits_map = {(l["ad_id"], l["scope_id"]): l for l in state.bundle.get("ad_limits", [])}
        metrics_map = {(m["ad_variant_id"], m["scope_id"]): m for m in state.computed_metrics}

        revised: List[Dict[str, Any]] = []
        remaining = budget
        for a in state.allocations:
            ad_id = a.get("ad_variant_id")
            scope_id = (a.get("scope") or {}).get("scope_id")
            amt = max(0.0, float(a.get("allocation_usd") or 0.0))
            sc = scopes_map.get(scope_id)
            if not sc or sc.get("eligible") != 1:
                continue
            met = metrics_map.get((ad_id, scope_id))
            if not met or met.get("primary", {}).get("status") != "confirmed" or met.get("primary", {}).get("value") is None:
                continue
            if not _secondary_is_verified(met, state.request):
                continue
            if sc.get("max_spend_usd") is not None:
                amt = min(amt, float(sc["max_spend_usd"]))
            lim = limits_map.get((ad_id, scope_id))
            if lim and lim.get("max_spend_usd") is not None:
                amt = min(amt, float(lim["max_spend_usd"]))
            amt = min(amt, remaining)
            if amt > 0:
                revised.append({
                    "ad_variant_id": ad_id,
                    "scope": {"scope_id": scope_id},
                    "allocation_usd": round(amt, 2),
                })
                remaining = round(remaining - amt, 2)

        updates = {
            "allocations": revised,
            "unallocated_budget_usd": round(max(0.0, remaining), 2),
            "revision_count": state.revision_count + 1,
            "rationale": f"{state.rationale} (Revised to enforce budget, eligibility, and secondary limits.)".strip(),
        }
        return _trace_update(state, "revision", {
            "allocations": revised,
            "unallocated_budget_usd": updates["unallocated_budget_usd"],
        }, updates)

    def final_decision(state: AgentState) -> Dict[str, Any]:
        row = format_decision_row(
            case_id=state.case_id,
            allocations=state.allocations,
            unallocated_budget_usd=state.unallocated_budget_usd,
            computed_metrics=state.computed_metrics,
            creative_recommendations=state.creative_recommendations,
            comparisons_output=state.comparisons_output,
            evidence_refs=state.evidence_refs,
            rationale=state.rationale,
        )
        return _trace_update(state, "final_decision", {"final_row": row}, {"final_row": row})

    def route_after_validation(state: AgentState) -> str:
        if state.validation_errors and state.revision_count < state.max_revisions:
            return "revision"
        return "final_decision"

    graph = StateGraph(AgentState)
    graph.add_node("request_understanding", request_understanding)
    graph.add_node("evidence_retrieval", evidence_retrieval)
    graph.add_node("performance_analysis", performance_analysis)
    graph.add_node("creative_analysis", creative_analysis)
    graph.add_node("ad_comparison", ad_comparison)
    graph.add_node("budget_allocation", budget_allocation)
    graph.add_node("constraint_validation", constraint_validation)
    graph.add_node("revision", revision)
    graph.add_node("final_decision", final_decision)

    graph.set_entry_point("request_understanding")
    graph.add_edge("request_understanding", "evidence_retrieval")
    graph.add_edge("evidence_retrieval", "performance_analysis")
    graph.add_edge("performance_analysis", "creative_analysis")
    graph.add_edge("creative_analysis", "ad_comparison")
    graph.add_edge("ad_comparison", "budget_allocation")
    graph.add_edge("budget_allocation", "constraint_validation")
    graph.add_conditional_edges(
        "constraint_validation",
        route_after_validation,
        {"revision": "revision", "final_decision": "final_decision"},
    )
    graph.add_edge("revision", "constraint_validation")
    graph.add_edge("final_decision", END)

    return graph.compile()
