"""Mocked-LLM tests for Phase 4 LangGraph Marketing Budget Allocation Agent."""

import json
import sys
from pathlib import Path

CODE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE_DIR))

from agent.graph import build_agent_graph  # noqa: E402
from agent.output_formatter import OUTPUT_COLUMNS  # noqa: E402
from agent.state import AgentState  # noqa: E402
from providers.gemini import ProviderQuotaExhausted  # noqa: E402
from db.sqlite_client import load_marketing_requests  # noqa: E402
import agent.graph as graph_module  # noqa: E402


def test_langgraph_workflow_and_budget_conservation():
    sample_df = load_marketing_requests(sample=True)
    case_id = str(sample_df.iloc[0]["case_id"])
    budget = float(sample_df.iloc[0]["budget_usd"])

    def mock_llm(prompt: str, ctx: dict) -> dict:
        return {
            "allocations": [],
            "creative_recommendations": [],
            "comparisons": [],
            "rationale": "Mocked LLM conservative plan.",
            "_usage": {"calls": 1, "input_tokens": 100, "output_tokens": 50},
        }

    app = build_agent_graph(llm_caller=mock_llm)
    out = app.invoke(AgentState(case_id=case_id, sample=True))

    row = out["final_row"]
    assert list(row.keys()) == OUTPUT_COLUMNS
    assert row["case_id"] == case_id
    allocs = json.loads(row["allocations_json"])
    assert isinstance(allocs, list)
    total_alloc = sum(float(a["allocation_usd"]) for a in allocs)
    assert round(total_alloc + float(row["unallocated_budget_usd"]), 2) == round(budget, 2)
    assert out["token_usage"]["calls"] == 1


def test_validation_revision_loop_clamps_overbudget():
    sample_df = load_marketing_requests(sample=True)
    case_id = str(sample_df.iloc[0]["case_id"])
    budget = float(sample_df.iloc[0]["budget_usd"])

    def overbudget_llm(prompt: str, ctx: dict) -> dict:
        state = ctx["state"]
        eligible = [s for s in state.bundle["scopes"] if s.get("eligible") == 1]
        scope_id = eligible[0]["scope_id"] if eligible else "unknown"
        return {
            "allocations": [
                {"ad_variant_id": "ad_1", "scope": {"scope_id": scope_id}, "allocation_usd": budget + 9999.0}
            ],
            "creative_recommendations": [],
            "comparisons": [],
            "rationale": "Overbudget test.",
        }

    app = build_agent_graph(llm_caller=overbudget_llm)
    out = app.invoke(AgentState(case_id=case_id, sample=True))

    assert out["revision_count"] >= 1
    row = out["final_row"]
    allocs = json.loads(row["allocations_json"])
    total_alloc = sum(float(a["allocation_usd"]) for a in allocs)
    assert total_alloc <= budget + 1e-6
    assert round(total_alloc + float(row["unallocated_budget_usd"]), 2) == round(budget, 2)


def test_llm_failure_fallback_and_as_of_cutoff():
    sample_df = load_marketing_requests(sample=True)
    case_id = str(sample_df.iloc[0]["case_id"])
    as_of = str(sample_df.iloc[0]["as_of"])

    def failing_llm(prompt: str, ctx: dict) -> dict:
        raise RuntimeError("Simulated LLM outage")

    app = build_agent_graph(llm_caller=failing_llm)
    out = app.invoke(AgentState(case_id=case_id, sample=True))

    assert out["final_row"]["case_id"] == case_id
    assert "DETERMINISTIC FALLBACK" in out["final_row"]["rationale"]
    for d in out["bundle"]["deliveries"]:
        assert str(d["delivery_date"]) <= as_of
    for o in out["bundle"]["outcomes"]:
        assert str(o["reported_on"]) <= as_of


def test_gemini_quota_exhaustion_stops_without_deterministic_fallback():
    sample_df = load_marketing_requests(sample=True)
    case_id = str(sample_df.iloc[0]["case_id"])

    def quota_llm(prompt: str, ctx: dict) -> dict:
        raise ProviderQuotaExhausted("QuotaError", 429, "RESOURCE_EXHAUSTED")

    app = build_agent_graph(llm_caller=quota_llm)
    try:
        app.invoke(AgentState(case_id=case_id, sample=True))
    except ProviderQuotaExhausted as exc:
        assert exc.google_status_category == "RESOURCE_EXHAUSTED"
    else:
        raise AssertionError("Quota exhaustion must stop the graph instead of using deterministic fallback")


def test_unverified_secondary_blocks_only_that_ad_and_keeps_other_ad_fundable(monkeypatch):
    request = {
        "case_id": "case_metric_guard", "as_of": "2026-09-30", "budget_usd": 100,
        "success_event": "qualified", "secondary_metric": "bad_rate", "secondary_operator": "<=",
        "secondary_limit_pct": 10, "question": "Allocate conservatively", "objective": "lower cost",
    }
    bundle = {
        "request": request,
        "deliveries": [
            {"delivery_id": "d_bad", "ad_id": "ad_bad", "scope_id": "scope_1", "delivery_date": "2026-09-01", "spend_usd": 10},
            {"delivery_id": "d_good", "ad_id": "ad_good", "scope_id": "scope_1", "delivery_date": "2026-09-01", "spend_usd": 10},
        ],
        "outcomes": [
            {"report_id": "o_bad", "delivery_id": "d_bad", "event": "qualified", "count": 2, "reported_on": "2026-09-10", "settles_on": None, "measurement_definition": "Final qualifying outcomes."},
            {"report_id": "o_good", "delivery_id": "d_good", "event": "qualified", "count": 2, "reported_on": "2026-09-10", "settles_on": None, "measurement_definition": "Final qualifying outcomes."},
        ],
        "secondary_reports": [
            {"report_id": "s_bad", "delivery_id": "d_bad", "metric": "bad_rate", "numerator": 1, "denominator": 20, "window_days": 7, "reported_on": "2026-09-10", "settles_on": None},
            {"report_id": "s_good", "delivery_id": "d_good", "metric": "bad_rate", "numerator": 1, "denominator": 20, "window_days": 7, "reported_on": "2026-09-10", "settles_on": "2026-09-11"},
        ],
        "scopes": [{"scope_id": "scope_1", "eligible": 1, "max_spend_usd": 100}],
        "ad_limits": [], "ads": [], "video_segments": [], "ab_tests": [],
    }
    monkeypatch.setattr(graph_module, "get_request_context", lambda case_id, sample=False: {
        "request": request, "campaign_brief": "brief", "evidence_ref": {"source_id": "case_metric_guard", "detail": "test"}
    })
    monkeypatch.setattr(graph_module, "retrieve_full_case_bundle", lambda case_id, sample=False: bundle)

    def request_both(prompt, ctx):
        return {
            "allocations": [
                {"ad_variant_id": "ad_bad", "scope": {"scope_id": "scope_1"}, "allocation_usd": 50},
                {"ad_variant_id": "ad_good", "scope": {"scope_id": "scope_1"}, "allocation_usd": 50},
            ],
            "creative_recommendations": [], "comparisons": [], "rationale": "test"
        }

    app = build_agent_graph(llm_caller=request_both)
    out = app.invoke(AgentState(case_id="case_metric_guard"))
    allocations = json.loads(out["final_row"]["allocations_json"])
    assert allocations == [{"ad_variant_id": "ad_good", "scope": {"scope_id": "scope_1"}, "allocation_usd": 50}]
    assert out["unallocated_budget_usd"] == 50
    metrics = {(m["ad_variant_id"], m["scope_id"]): m for m in out["computed_metrics"]}
    assert metrics[("ad_bad", "scope_1")] ["_evidence_state"]["secondary"] == "ambiguous"
    assert metrics[("ad_good", "scope_1")]["secondary"]["meets_limit"] is True
