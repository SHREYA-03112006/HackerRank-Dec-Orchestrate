"""Exact output.csv schema formatter."""

import json
from typing import Any, Dict, List

OUTPUT_COLUMNS = [
    "case_id",
    "allocations_json",
    "unallocated_budget_usd",
    "decision_metrics_json",
    "creative_recommendations_json",
    "comparisons_json",
    "evidence_refs_json",
    "rationale",
]


def _compact_json(obj: Any) -> str:
    return json.dumps(obj, separators=(",", ":"), ensure_ascii=False)


def format_decision_row(
    case_id: str,
    allocations: List[Dict[str, Any]],
    unallocated_budget_usd: float,
    computed_metrics: List[Dict[str, Any]],
    creative_recommendations: List[Dict[str, Any]],
    comparisons_output: List[Dict[str, Any]],
    evidence_refs: List[Dict[str, str]],
    rationale: str,
) -> Dict[str, Any]:
    """Format a single case decision into the exact required output.csv columns."""
    decision_metrics = [
        {
            "ad_variant_id": m["ad_variant_id"],
            "scope": {"scope_id": m["scope_id"]},
            "primary": m["primary"],
            "secondary": m["secondary"],
        }
        for m in computed_metrics
    ]

    # Deduplicate evidence_refs by source_id
    seen = set()
    unique_refs = []
    for ref in evidence_refs:
        sid = ref.get("source_id", "")
        if sid and sid not in seen:
            seen.add(sid)
            unique_refs.append({"source_id": sid, "detail": ref.get("detail", "")})

    return {
        "case_id": case_id,
        "allocations_json": _compact_json(allocations),
        "unallocated_budget_usd": round(float(unallocated_budget_usd), 2),
        "decision_metrics_json": _compact_json(decision_metrics),
        "creative_recommendations_json": _compact_json(creative_recommendations),
        "comparisons_json": _compact_json(comparisons_output),
        "evidence_refs_json": _compact_json(unique_refs),
        "rationale": rationale.strip() or "Insufficient evidence to allocate remaining budget.",
    }
