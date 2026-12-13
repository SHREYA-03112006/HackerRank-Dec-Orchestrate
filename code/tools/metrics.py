"""Deterministic metric calculation, constraint checks, and A/B comparison tools."""

from collections import defaultdict
import re
from typing import Any, Dict, Iterable, List, Optional, Tuple


def _check_operator(value: Optional[float], operator: Optional[str], limit: Optional[float]) -> Optional[bool]:
    """Evaluate secondary metric limit; return None if value or limit is missing."""
    if value is None or operator is None or limit is None:
        return None
    op = operator.strip()
    if op == "<=":
        return value <= limit
    if op == "<":
        return value < limit
    if op == ">=":
        return value >= limit
    if op == ">":
        return value > limit
    if op == "==":
        return value == limit
    return None


def _add_evidence_detail(refs: List[Dict[str, str]], source_id: str, detail: str) -> None:
    """Keep multiple reasons for one source together for the output formatter's ID deduplication."""
    for ref in refs:
        if ref.get("source_id") == source_id:
            if detail not in ref.get("detail", ""):
                ref["detail"] = f"{ref.get('detail', '').rstrip()} {detail}".strip()
            return
    refs.append({"source_id": source_id, "detail": detail})


def _by_cutoff(rows: Iterable[Dict[str, Any]], as_of: str) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Return visible and future rows without interpreting missing dates as zero/visible evidence."""
    visible, future = [], []
    for row in rows:
        reported = row.get("reported_on")
        if reported is not None and str(reported) > as_of:
            future.append(row)
        elif reported is not None:
            visible.append(row)
        else:
            # Without a publication date, the record cannot be proven available at as_of.
            future.append(row)
    return visible, future


def _definition(row: Dict[str, Any]) -> str:
    return str(row.get("measurement_definition") or "").strip()


def _is_explicit_final(row: Dict[str, Any]) -> bool:
    text = _definition(row).lower()
    negated = re.search(
        r"\b(?:not|never|no|non[- ])\s+(?:the\s+)?(?:final|settled|reconciled)\b"
        r"|\b(?:final|settled|reconciled)\b.{0,45}\b(?:not|unknown|unclear|incomplete|pending|provisional)\b",
        text,
    )
    if negated or _is_open_text(text):
        return False
    return bool(re.search(r"\b(?:final|settled)\b|\bfully reconciled\b", text))


def _is_open_text(text: str) -> bool:
    return bool(re.search(r"\b(?:still open|review is open|review remains open|pending|provisional)\b", text))


def _is_open(row: Dict[str, Any], as_of: str) -> bool:
    text = _definition(row).lower()
    expected = row.get("settles_on")
    return _is_open_text(text) or (
        expected is not None and str(expected) > as_of
    )


def _replacement_target(row: Dict[str, Any], candidates: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Find prior reports explicitly named as replaced/reconciled by the row's definition."""
    text = _definition(row).lower()
    negated = re.search(
        r"\b(?:not|never|no|without)\b.{0,50}\b(?:replace|supersed|reconcil|correct|remov|exclud)\w*\b"
        r"|\bnot\s+(?:a\s+)?replacement\b",
        text,
    )
    direct_action = re.search(
        r"\b(?:replac(?:e|es|ed|ing)|supersed(?:e|es|ed|ing)|correct(?:s|ed|ing)?|"
        r"revis(?:e|es|ed|ing))\b.{0,100}\b(?:report|snapshot|count|total|outcome|prior|previous|cumulative)\b"
        r"|\b(?:report|snapshot|count|total|outcome|prior|previous|cumulative)\b.{0,100}\b"
        r"(?:replac(?:e|es|ed|ing)|supersed(?:e|es|ed|ing)|correct(?:s|ed|ing)?|revis(?:e|es|ed|ing))\b",
        text,
    )
    reconciliation_action = re.search(
        r"\breconcil(?:iation|e|es|ed|ing)\b.{0,100}\b(?:remov|exclud|correct|adjust|replac|supersed)\w*\b",
        text,
    )
    if negated or not (direct_action or reconciliation_action):
        return []
    named = [r for r in candidates if r is not row and r.get("report_id") and str(r["report_id"]).lower() in text]
    if named:
        return named
    # Some dataset notes say a signed review is "replacing the cumulative snapshot" without
    # naming its ID. In that case, the explicit replacement language plus a unique earlier
    # publication identifies the replaced snapshot; chronology alone never does.
    earlier = [r for r in candidates if r is not row and r.get("reported_on") is not None
               and row.get("reported_on") is not None and str(r["reported_on"]) < str(row["reported_on"])]
    return earlier if len(earlier) == 1 else []


def _select_versions(rows: List[Dict[str, Any]], as_of: str) -> Dict[str, Any]:
    """Select report versions only when explicit text supports precedence; retain ambiguity otherwise."""
    visible, future = _by_cutoff(rows, as_of)
    refs: List[Dict[str, str]] = []
    if not visible:
        for row in future:
            refs.append({"source_id": str(row.get("report_id", "")), "detail": "Excluded: report was not available by as_of."})
        return {"state": "pending" if future else "unavailable", "rows": [], "refs": refs,
                "reason": "No report was available by as_of." if future else "No report exists."}

    superseded = set()
    for row in visible:
        for replaced in _replacement_target(row, visible):
            superseded.add(str(replaced.get("report_id")))
    selected = [r for r in visible if str(r.get("report_id")) not in superseded]
    for row in visible:
        rid = str(row.get("report_id", ""))
        if rid in superseded:
            refs.append({"source_id": rid, "detail": "Excluded: explicitly superseded/reconciled by a later visible report."})

    if len(selected) == 1:
        row = selected[0]
        if _is_open(row, as_of):
            state, reason = "pending", "Report explicitly indicates an open review or future expected settlement."
        elif _is_explicit_final(row):
            state, reason = "confirmed", "Report explicitly marks the measurement final and was available by as_of."
        elif row.get("settles_on") is not None and str(row["settles_on"]) <= as_of:
            state, reason = "confirmed", "Settlement date is on or before as_of."
        else:
            state, reason = "ambiguous", "Report finality is not established by explicit finality or settlement evidence."
        refs.append({"source_id": str(row.get("report_id", "")), "detail": f"Selected: {reason}"})
        for row2 in future:
            refs.append({"source_id": str(row2.get("report_id", "")), "detail": "Excluded: report was not available by as_of."})
        return {"state": state, "rows": [row], "refs": refs, "reason": reason}

    # Multiple records can be additive only when they represent distinct delivery IDs; callers
    # select per delivery/event or delivery/metric, so duplicates here are unresolved absent explicit links.
    refs.extend({"source_id": str(r.get("report_id", "")), "detail": "Conflict: multiple visible report versions remain without explicit supersession."} for r in selected)
    refs.extend({"source_id": str(r.get("report_id", "")), "detail": "Excluded: report was not available by as_of."} for r in future)
    return {"state": "ambiguous", "rows": selected, "refs": refs,
            "reason": "Multiple visible report versions remain without explicit supersession evidence."}


def _report_key(row: Dict[str, Any], value_field: str) -> Tuple[Any, ...]:
    return (row.get("delivery_id"), row.get("event") if value_field == "count" else row.get("metric"))


def _select_report_groups(rows: List[Dict[str, Any]], value_field: str, as_of: str) -> List[Dict[str, Any]]:
    groups: Dict[Tuple[Any, ...], List[Dict[str, Any]]] = defaultdict(list)
    for row in rows:
        groups[_report_key(row, value_field)].append(row)
    selected = []
    for group in groups.values():
        selected.append(_select_versions(group, as_of))
    return selected


def _aggregate_outcomes(deliveries: List[Dict[str, Any]], reports: List[Dict[str, Any]], as_of: str,
                        success_event: Optional[str]) -> Dict[str, Any]:
    by_delivery: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for group in _select_report_groups(reports, "count", as_of):
        rows = group["rows"]
        if not rows:
            continue
        for row in rows:
            if success_event and row.get("event") != success_event:
                continue
            by_delivery[str(row.get("delivery_id"))].append((group, row))

    total = 0
    has_measurement = False
    complete = True
    states, refs = [], []
    for d in deliveries:
        entries = by_delivery.get(str(d.get("delivery_id")), [])
        if not entries:
            states.append("unavailable")
            complete = False
            continue
        for group, row in entries:
            state = group["state"]
            states.append(state)
            refs.extend(group["refs"])
            value = row.get("count")
            if state not in {"confirmed", "pending"} or value is None:
                complete = False
                continue
            has_measurement = True
            total += int(value)

    if any(s == "ambiguous" for s in states):
        state = "ambiguous"
    elif any(s == "unavailable" for s in states):
        state = "unavailable"
    elif any(s == "pending" for s in states):
        state = "pending"
    elif states and all(s == "confirmed" for s in states) and complete and has_measurement:
        state = "confirmed"
    else:
        state = "unavailable"
    return {"value": total if complete and has_measurement else None, "state": state, "refs": refs}


def _aggregate_secondary(deliveries: List[Dict[str, Any]], reports: List[Dict[str, Any]], as_of: str,
                         metric: Optional[str]) -> Dict[str, Any]:
    selected_groups = []
    refs: List[Dict[str, str]] = []
    for group in _select_report_groups(reports, "numerator", as_of):
        group_rows = group["rows"]
        if metric and group_rows and group_rows[0].get("metric") != metric:
            continue
        selected_groups.append(group)
        refs.extend(group["refs"])

    by_delivery: Dict[str, List[Tuple[Dict[str, Any], Dict[str, Any]]]] = defaultdict(list)
    for group in selected_groups:
        for row in group["rows"]:
            by_delivery[str(row.get("delivery_id"))].append((group, row))

    # Window is a semantic dimension: only combine rows with the same window, and only when
    # each selected delivery has one usable record in that window.
    by_window: Dict[Any, List[Tuple[Dict[str, Any], Dict[str, Any]]]] = defaultdict(list)
    invalid_window = False
    unresolved_states = []
    for d in deliveries:
        for group, row in by_delivery.get(str(d.get("delivery_id")), []):
            window = row.get("window_days")
            group_state = group["state"]
            unresolved_states.append(group_state)
            try:
                window_days = int(window)
                valid_window = window is not None and not isinstance(window, bool) and window_days > 0 and float(window) == window_days
            except (TypeError, ValueError, OverflowError):
                valid_window = False
                window_days = None
            if not valid_window:
                invalid_window = True
                _add_evidence_detail(
                    refs,
                    str(row.get("report_id", "")),
                    f"Excluded: invalid or missing window_days ({window!r}); a positive reporting window is required.",
                )
                continue
            by_window[window_days].append((group, row))
    missing_delivery = any(not by_delivery.get(str(d.get("delivery_id"))) for d in deliveries)

    usable = []
    for window, items in by_window.items():
        num, den = 0, 0
        complete = True
        for group, row in items:
            state = group["state"]
            n, d = row.get("numerator"), row.get("denominator")
            if state != "confirmed" or n is None or d is None or int(d) <= 0:
                complete = False
                continue
            num += int(n)
            den += int(d)
        if complete and den > 0:
            usable.append({"window_days": window, "numerator": num, "denominator": den,
                           "value": round(100.0 * num / den, 4), "status": "confirmed"})

    if invalid_window:
        state = "ambiguous" if "ambiguous" in unresolved_states else "unavailable"
        value = None
    elif missing_delivery:
        state, value = "unavailable", None
        refs.append({"source_id": "", "detail": "Unavailable: at least one in-scope delivery has no usable report for the requested secondary metric."})
    elif len(usable) == 1 and len(by_window) == 1:
        chosen = usable[0]
        state, value = "confirmed", chosen["value"]
    elif len(usable) > 1 or len(by_window) > 1:
        state, value = "ambiguous", None
        refs.append({"source_id": "", "detail": "Incompatible secondary reporting windows were kept separate and not pooled."})
    elif "pending" in unresolved_states:
        state, value = "pending", None
    elif "ambiguous" in unresolved_states:
        state, value = "ambiguous", None
    else:
        state, value = "unavailable", None
    return {"value": value, "state": state, "windows": usable, "refs": refs}


def compute_ad_scope_metrics(bundle: Dict[str, Any]) -> Dict[str, Any]:
    """Compute per-ad/scope metrics while retaining report-selection evidence and uncertainty."""
    req = bundle["request"]
    as_of = str(req["as_of"])
    success_event = req.get("success_event")
    secondary_metric = req.get("secondary_metric")
    secondary_op = req.get("secondary_operator")
    secondary_limit = req.get("secondary_limit_pct")

    grouped: Dict[tuple, List[Dict[str, Any]]] = defaultdict(list)
    for d in bundle["deliveries"]:
        if d.get("delivery_date") and str(d["delivery_date"]) > as_of:
            continue
        grouped[(d["ad_id"], d["scope_id"])].append(d)

    visible_outcomes, future_outcomes = _by_cutoff(bundle.get("outcomes", []), as_of)
    visible_secondary, future_secondary = _by_cutoff(bundle.get("secondary_reports", []), as_of)
    results, evidence_refs = [], []
    for (ad_id, scope_id), deliveries in sorted(grouped.items()):
        delivery_ids = {str(d["delivery_id"]) for d in deliveries}
        outcomes = [r for r in visible_outcomes if str(r.get("delivery_id")) in delivery_ids]
        secondary = [r for r in visible_secondary if str(r.get("delivery_id")) in delivery_ids]
        spend = sum(float(d["spend_usd"]) for d in deliveries if d.get("spend_usd") is not None)
        impressions = sum(int(d["impressions"]) for d in deliveries if d.get("impressions") is not None)
        clicks = sum(int(d["clicks"]) for d in deliveries if d.get("clicks") is not None)

        primary = _aggregate_outcomes(deliveries, outcomes, as_of, success_event)
        cpo = round(spend / primary["value"], 4) if primary["value"] is not None and primary["value"] > 0 and primary["state"] in {"confirmed", "pending"} else None
        pstatus = primary["state"] if primary["state"] in {"confirmed", "pending"} else "unavailable"
        if primary["state"] == "confirmed" and cpo is None:
            pstatus = "unavailable"

        sec = _aggregate_secondary(deliveries, secondary, as_of, secondary_metric)
        meets = _check_operator(sec["value"], secondary_op, secondary_limit) if sec["state"] == "confirmed" else None
        sstatus = sec["state"] if sec["state"] in {"confirmed", "pending"} else "unavailable"
        metric_refs = primary["refs"] + sec["refs"]
        for row in future_outcomes + future_secondary:
            if str(row.get("delivery_id")) in delivery_ids:
                metric_refs.append({"source_id": str(row.get("report_id", "")), "detail": "Excluded: report was not available by as_of."})
        # Retain an internal state without introducing an unsupported output status.
        results.append({
            "ad_variant_id": ad_id,
            "scope_id": scope_id,
            "spend_usd": round(spend, 2),
            "impressions": impressions,
            "clicks": clicks,
            "qualifying_outcomes": primary["value"],
            "primary": {"name": "cost_per_outcome", "value": cpo, "unit": "USD", "status": pstatus},
            "secondary": {"name": secondary_metric, "value": sec["value"], "unit": "percent", "status": sstatus,
                          "operator": secondary_op, "limit": secondary_limit, "meets_limit": meets},
            "_evidence_state": {"primary": primary["state"], "secondary": sec["state"]},
            "_evidence_explanation": {"primary": primary.get("reason", primary["state"]),
                                      "secondary": sec["state"]},
            "_secondary_window_results": sec.get("windows", []),
        })
        evidence_refs.extend(metric_refs)

    # Unmatched reports are not silently discarded; they remain reviewable in evidence references.
    for row in visible_outcomes + visible_secondary:
        if not any(str(d.get("delivery_id")) == str(row.get("delivery_id")) for d in bundle["deliveries"]):
            evidence_refs.append({"source_id": str(row.get("report_id", "")), "detail": "Excluded: no matching in-scope delivery."})
    return {"metrics": results, "evidence_refs": evidence_refs}


def compare_ab_arms(bundle: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Aggregate A/B arms using the same cutoff, version selection and finality rules as metrics."""
    ab_rows = bundle.get("ab_tests", [])
    if not ab_rows:
        return []
    req = bundle["request"]
    as_of = str(req["as_of"])
    delivery_map = {str(d["delivery_id"]): d for d in bundle.get("deliveries", [])
                    if not d.get("delivery_date") or str(d["delivery_date"]) <= as_of}
    visible_outcomes, future_outcomes = _by_cutoff(bundle.get("outcomes", []), as_of)
    visible_secondary, future_secondary = _by_cutoff(bundle.get("secondary_reports", []), as_of)
    success_event = req.get("success_event")
    secondary_metric = req.get("secondary_metric")
    secondary_operator = req.get("secondary_operator")
    secondary_limit = req.get("secondary_limit_pct")
    by_comp: Dict[str, Dict[str, List[Dict[str, Any]]]] = defaultdict(lambda: defaultdict(list))
    for row in ab_rows:
        by_comp[row["comparison_id"]][row["arm_id"]].append(row)

    comparisons = []
    for comp_id, arms in sorted(by_comp.items()):
        summaries, varied, fixed = {}, set(), set()
        arm_memberships: Dict[str, set] = defaultdict(set)
        for arm_id, rows in arms.items():
            for row in rows:
                arm_memberships[str(row["delivery_id"])].add(arm_id)
        conflicting_memberships = {
            delivery_id: sorted(member_arms)
            for delivery_id, member_arms in arm_memberships.items()
            if len(member_arms) > 1
        }
        for arm_id, rows in sorted(arms.items()):
            unique_delivery_ids = list(dict.fromkeys(str(r["delivery_id"]) for r in rows))
            deliveries = [delivery_map[did] for did in unique_delivery_ids if did in delivery_map]
            if conflicting_memberships:
                conflict_refs = [
                    {"source_id": did,
                     "detail": f"Excluded: delivery is assigned to multiple arms ({', '.join(member_arms)})."}
                    for did, member_arms in sorted(conflicting_memberships.items())
                ]
                summaries[arm_id] = {
                    "delivery_ids": [str(d["delivery_id"]) for d in deliveries],
                    "spend_usd": None,
                    "qualifying_outcomes": None,
                    "cost_per_outcome": None,
                    "status": "unavailable",
                    "secondary": {
                        "name": secondary_metric, "value": None, "unit": "percent", "status": "unavailable",
                        "operator": secondary_operator, "limit": secondary_limit, "meets_limit": None, "windows": [],
                    },
                    "evidence_refs": conflict_refs,
                }
                for r in rows:
                    if r.get("changed_element"):
                        varied.add(r["changed_element"])
                    if r.get("held_fixed"):
                        fixed.add(r["held_fixed"])
                continue
            reports = [r for r in visible_outcomes if str(r.get("delivery_id")) in {str(d["delivery_id"]) for d in deliveries}]
            primary = _aggregate_outcomes(deliveries, reports, as_of, success_event)
            arm_secondary_reports = [r for r in visible_secondary
                                     if str(r.get("delivery_id")) in {str(d["delivery_id"]) for d in deliveries}]
            secondary = _aggregate_secondary(deliveries, arm_secondary_reports, as_of, secondary_metric)
            arm_refs = list(primary["refs"])
            arm_refs.extend(secondary["refs"])
            delivery_ids = {str(d["delivery_id"]) for d in deliveries}
            arm_refs.extend({"source_id": str(r.get("report_id", "")),
                             "detail": "Excluded: report was not available by as_of."}
                            for r in future_outcomes if str(r.get("delivery_id")) in delivery_ids
                            and (not success_event or r.get("event") == success_event))
            arm_refs.extend({"source_id": str(r.get("report_id", "")),
                             "detail": "Excluded: report was not available by as_of."}
                            for r in future_secondary if str(r.get("delivery_id")) in delivery_ids
                            and (not secondary_metric or r.get("metric") == secondary_metric))
            spend_values = [d.get("spend_usd") for d in deliveries]
            spend = sum(float(v) for v in spend_values if v is not None)
            count = primary["value"]
            cpo = round(spend / count, 4) if primary["state"] in {"confirmed", "pending"} and count is not None and count > 0 else None
            meets_limit = (_check_operator(secondary["value"], secondary_operator, secondary_limit)
                           if secondary["state"] == "confirmed" else None)
            summaries[arm_id] = {
                "delivery_ids": [str(d["delivery_id"]) for d in deliveries],
                "spend_usd": round(spend, 2),
                "qualifying_outcomes": count,
                "cost_per_outcome": cpo,
                "status": primary["state"] if primary["state"] in {"confirmed", "pending"} else "unavailable",
                "secondary": {
                    "name": secondary_metric,
                    "value": secondary["value"],
                    "unit": "percent",
                    "status": secondary["state"] if secondary["state"] in {"confirmed", "pending"} else "unavailable",
                    "operator": secondary_operator,
                    "limit": secondary_limit,
                    "meets_limit": meets_limit,
                    "windows": secondary.get("windows", []),
                },
                "evidence_refs": arm_refs,
            }
            for r in rows:
                if r.get("changed_element"):
                    varied.add(r["changed_element"])
                if r.get("held_fixed"):
                    fixed.add(r["held_fixed"])
        comparison = {"comparison_id": comp_id, "arms": summaries, "varied": sorted(varied), "held_fixed": sorted(fixed)}
        if conflicting_memberships:
            comparison.update({
                "evidence_state": "ambiguous",
                "available": False,
                "reason": "A delivery is assigned to multiple arms, so the comparison cannot be interpreted without double-counting or misattribution.",
            })
        comparisons.append(comparison)
    return comparisons
