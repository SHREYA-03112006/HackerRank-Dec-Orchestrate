"""Reusable SQLite/CSV/Brief retrieval tools with strict as_of cutoff enforcement."""

from typing import Any, Dict, List, Optional

from db.sqlite_client import (
    load_campaign_brief,
    load_marketing_requests,
    query_sqlite,
)


def get_request_context(case_id: str, sample: bool = False) -> Dict[str, Any]:
    """Retrieve the marketing request row and its campaign brief for a case_id."""
    df = load_marketing_requests(sample=sample)
    matches = df[df["case_id"] == case_id]
    if matches.empty:
        raise ValueError(f"case_id '{case_id}' not found in marketing requests")
    row = matches.iloc[0].to_dict()
    # Convert NaN to None for clean JSON/dataclass handling
    request = {k: (None if (v != v) else v) for k, v in row.items()}
    brief = load_campaign_brief(request["campaign_id"])
    return {
        "request": request,
        "campaign_brief": brief,
        "evidence_ref": {
            "source_id": f"campaign_brief:{request['campaign_id']}",
            "detail": f"Campaign brief and request parameters for {case_id} as of {request['as_of']}.",
        },
    }


def get_case_scopes(case_id: str, eligible_only: bool = False) -> List[Dict[str, Any]]:
    """Retrieve scopes for a case_id from case_scopes.sqlite."""
    sql = "SELECT * FROM case_scopes WHERE case_id = ?"
    if eligible_only:
        sql += " AND eligible = 1"
    return query_sqlite("case_scopes", sql, (case_id,))


def get_ads_for_campaign(campaign_id: str, include_peers: bool = True) -> List[Dict[str, Any]]:
    """Retrieve client and optionally peer ads for a campaign_id from ads.sqlite."""
    if include_peers:
        return query_sqlite("ads", "SELECT * FROM ads WHERE campaign_id = ?", (campaign_id,))
    return query_sqlite(
        "ads",
        "SELECT * FROM ads WHERE campaign_id = ? AND (ad_source IS NULL OR ad_source != 'peer')",
        (campaign_id,),
    )


def get_delivery_reports(scope_ids: List[str], as_of: str) -> List[Dict[str, Any]]:
    """Retrieve delivery_report rows for given scope_ids up to as_of."""
    if not scope_ids:
        return []
    placeholders = ",".join("?" for _ in scope_ids)
    sql = (
        f"SELECT * FROM delivery_report "
        f"WHERE scope_id IN ({placeholders}) AND delivery_date <= ?"
    )
    return query_sqlite("delivery_report", sql, (*scope_ids, as_of))


def get_outcome_reports(delivery_ids: List[str], as_of: str) -> List[Dict[str, Any]]:
    """Retrieve outcome_reports for given delivery_ids reported on or before as_of."""
    if not delivery_ids:
        return []
    placeholders = ",".join("?" for _ in delivery_ids)
    sql = (
        f"SELECT * FROM outcome_reports "
        f"WHERE delivery_id IN ({placeholders}) AND reported_on <= ?"
    )
    return query_sqlite("outcome_reports", sql, (*delivery_ids, as_of))


def get_secondary_reports(delivery_ids: List[str], as_of: str) -> List[Dict[str, Any]]:
    """Retrieve secondary_reports for given delivery_ids reported on or before as_of."""
    if not delivery_ids:
        return []
    placeholders = ",".join("?" for _ in delivery_ids)
    sql = (
        f"SELECT * FROM secondary_reports "
        f"WHERE delivery_id IN ({placeholders}) AND reported_on <= ?"
    )
    return query_sqlite("secondary_reports", sql, (*delivery_ids, as_of))


def get_ad_limits(scope_ids: List[str], as_of: str) -> List[Dict[str, Any]]:
    """Retrieve ad_limits for given scope_ids effective and reported on or before as_of."""
    if not scope_ids:
        return []
    placeholders = ",".join("?" for _ in scope_ids)
    sql = (
        f"SELECT * FROM ad_limits "
        f"WHERE scope_id IN ({placeholders}) "
        f"AND (reported_on IS NULL OR reported_on <= ?) "
        f"AND (effective_on IS NULL OR effective_on <= ?)"
    )
    return query_sqlite("ad_limits", sql, (*scope_ids, as_of, as_of))


def get_ab_tests(delivery_ids: List[str], as_of: str) -> List[Dict[str, Any]]:
    """Retrieve ab_tests rows for given delivery_ids reported on or before as_of."""
    if not delivery_ids:
        return []
    placeholders = ",".join("?" for _ in delivery_ids)
    sql = (
        f"SELECT * FROM ab_tests "
        f"WHERE delivery_id IN ({placeholders}) AND reported_on <= ?"
    )
    return query_sqlite("ab_tests", sql, (*delivery_ids, as_of))


def get_video_segment_metrics(delivery_ids: List[str], as_of: str) -> List[Dict[str, Any]]:
    """Retrieve video_segment_metrics for given delivery_ids reported on or before as_of."""
    if not delivery_ids:
        return []
    placeholders = ",".join("?" for _ in delivery_ids)
    sql = (
        f"SELECT * FROM video_segment_metrics "
        f"WHERE delivery_id IN ({placeholders}) AND reported_on <= ?"
    )
    return query_sqlite("video_segment_metrics", sql, (*delivery_ids, as_of))


def retrieve_full_case_bundle(case_id: str, sample: bool = False) -> Dict[str, Any]:
    """Retrieve all cutoff-filtered records for a single case_id."""
    ctx = get_request_context(case_id, sample=sample)
    req = ctx["request"]
    as_of = str(req["as_of"])
    campaign_id = str(req["campaign_id"])

    scopes = get_case_scopes(case_id, eligible_only=False)
    scope_ids = [s["scope_id"] for s in scopes]
    ads = get_ads_for_campaign(campaign_id, include_peers=True)
    deliveries = get_delivery_reports(scope_ids, as_of)
    delivery_ids = [d["delivery_id"] for d in deliveries]

    outcomes = get_outcome_reports(delivery_ids, as_of)
    secondary = get_secondary_reports(delivery_ids, as_of)
    ad_limits = get_ad_limits(scope_ids, as_of)
    ab_tests = get_ab_tests(delivery_ids, as_of)
    video_segments = get_video_segment_metrics(delivery_ids, as_of)

    return {
        "request": req,
        "campaign_brief": ctx["campaign_brief"],
        "scopes": scopes,
        "ads": ads,
        "deliveries": deliveries,
        "outcomes": outcomes,
        "secondary_reports": secondary,
        "ad_limits": ad_limits,
        "ab_tests": ab_tests,
        "video_segments": video_segments,
    }
