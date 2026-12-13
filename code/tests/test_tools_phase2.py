"""Tests for Phase 2 data retrieval, as_of cutoff, metrics, and A/B comparisons."""

import sys
from pathlib import Path

import pytest

CODE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE_DIR))

from db.sqlite_client import load_marketing_requests  # noqa: E402
from tools.metrics import (  # noqa: E402
    _check_operator,
    compare_ab_arms,
    compute_ad_scope_metrics,
)
from tools.retrieval import (  # noqa: E402
    get_delivery_reports,
    retrieve_full_case_bundle,
)


def test_retrieve_full_case_bundle_dynamic():
    sample_df = load_marketing_requests(sample=True)
    first_case_id = str(sample_df.iloc[0]["case_id"])
    bundle = retrieve_full_case_bundle(first_case_id, sample=True)

    assert bundle["request"]["case_id"] == first_case_id
    assert len(bundle["campaign_brief"]) > 0
    assert len(bundle["scopes"]) > 0
    assert len(bundle["ads"]) > 0


def test_as_of_cutoff_filters_future_records():
    sample_df = load_marketing_requests(sample=True)
    first_case_id = str(sample_df.iloc[0]["case_id"])
    bundle = retrieve_full_case_bundle(first_case_id, sample=True)
    scope_ids = [s["scope_id"] for s in bundle["scopes"]]

    # An impossibly early cutoff should return 0 deliveries
    early_deliveries = get_delivery_reports(scope_ids, "1999-01-01")
    assert early_deliveries == []


def test_compute_metrics_and_ab_comparisons():
    sample_df = load_marketing_requests(sample=True)
    # Test across first 5 sample cases
    for case_id in sample_df["case_id"].head(5):
        bundle = retrieve_full_case_bundle(str(case_id), sample=True)
        computed = compute_ad_scope_metrics(bundle)
        assert "metrics" in computed
        assert "evidence_refs" in computed
        for m in computed["metrics"]:
            assert m["primary"]["status"] in {"confirmed", "pending", "unavailable"}
            assert m["secondary"]["status"] in {"confirmed", "pending", "unavailable"}

        comps = compare_ab_arms(bundle)
        assert isinstance(comps, list)


def test_missing_data_and_operator_edge_cases():
    assert _check_operator(None, "<=", 10.0) is None
    assert _check_operator(8.0, "<=", None) is None
    assert _check_operator(8.0, "<=", 10.0) is True
    assert _check_operator(12.0, "<=", 10.0) is False

    with pytest.raises(ValueError):
        retrieve_full_case_bundle("NONEXISTENT_CASE_ID_999", sample=True)


def test_metric_status_does_not_promote_unsettled_or_missing_evidence():
    bundle = {
        "request": {"as_of": "2026-01-10", "success_event": "qualified", "secondary_metric": "bad_rate", "secondary_operator": "<=", "secondary_limit_pct": 5},
        "deliveries": [{"delivery_id": "d1", "ad_id": "a1", "scope_id": "s1", "spend_usd": 10, "impressions": 100, "clicks": 5}],
        "outcomes": [{"report_id": "o1", "delivery_id": "d1", "event": "qualified", "count": 2, "reported_on": "2026-01-09", "settles_on": "2026-01-12"}],
        "secondary_reports": [],
    }
    metric = compute_ad_scope_metrics(bundle)["metrics"][0]
    assert metric["primary"] == {"name": "cost_per_outcome", "value": 5.0, "unit": "USD", "status": "pending"}
    assert metric["secondary"]["status"] == "unavailable"
    assert metric["secondary"]["value"] is None
    assert metric["secondary"]["meets_limit"] is None


def test_metric_uses_as_of_cutoff_and_keeps_future_reports_out():
    bundle = {
        "request": {"as_of": "2026-01-10", "success_event": "qualified", "secondary_metric": "bad_rate", "secondary_operator": "<=", "secondary_limit_pct": 5},
        "deliveries": [{"delivery_id": "d1", "ad_id": "a1", "scope_id": "s1", "delivery_date": "2026-01-01", "spend_usd": 10}],
        "outcomes": [{"report_id": "o1", "delivery_id": "d1", "event": "qualified", "count": 2, "reported_on": "2026-01-12", "settles_on": None}],
        "secondary_reports": [{"report_id": "s1", "delivery_id": "d1", "metric": "bad_rate", "numerator": 1, "denominator": 10, "reported_on": "2026-01-12", "settles_on": None}],
    }
    metric = compute_ad_scope_metrics(bundle)["metrics"][0]
    assert metric["primary"]["status"] == "unavailable"
    assert metric["primary"]["value"] is None
    assert metric["secondary"]["status"] == "unavailable"
    assert metric["secondary"]["value"] is None
    assert any(r["source_id"] == "o1" and "not available by as_of" in r["detail"] for r in compute_ad_scope_metrics(bundle)["evidence_refs"])


def _metric_bundle(outcomes=None, secondary=None, as_of="2026-09-30", deliveries=None):
    return {
        "request": {"as_of": as_of, "success_event": "qualified", "secondary_metric": "bad_rate",
                    "secondary_operator": "<=", "secondary_limit_pct": 10},
        "deliveries": deliveries or [
            {"delivery_id": "d1", "ad_id": "a1", "scope_id": "s1", "delivery_date": "2026-09-01",
             "spend_usd": 100, "impressions": 1000, "clicks": 20}],
        "outcomes": outcomes or [],
        "secondary_reports": secondary or [],
    }


def test_explicit_reconciliation_replaces_snapshot_without_double_counting():
    bundle = _metric_bundle(outcomes=[
        {"report_id": "old", "delivery_id": "d1", "event": "qualified", "count": 10,
         "reported_on": "2026-09-10", "settles_on": None, "measurement_definition": "Cumulative snapshot."},
        {"report_id": "new", "delivery_id": "d1", "event": "qualified", "count": 8,
         "reported_on": "2026-09-12", "settles_on": None,
         "measurement_definition": "Signed reconciliation replacing the cumulative snapshot; final unique outcomes."},
    ])
    result = compute_ad_scope_metrics(bundle)
    metric = result["metrics"][0]
    assert metric["qualifying_outcomes"] == 8
    assert metric["primary"]["value"] == 12.5
    assert metric["primary"]["status"] == "confirmed"
    refs = {r["source_id"]: r["detail"] for r in result["evidence_refs"]}
    assert "superseded" in refs["old"]
    assert "Selected" in refs["new"]


def test_explicitly_final_null_settlement_is_confirmed_and_zero_is_preserved():
    bundle = _metric_bundle(outcomes=[
        {"report_id": "final-zero", "delivery_id": "d1", "event": "qualified", "count": 0,
         "reported_on": "2026-09-20", "settles_on": None,
         "measurement_definition": "Final unique qualifying outcomes after reconciliation."},
    ])
    metric = compute_ad_scope_metrics(bundle)["metrics"][0]
    assert metric["qualifying_outcomes"] == 0
    assert metric["_evidence_state"]["primary"] == "confirmed"
    assert metric["primary"]["value"] is None  # cost per zero outcomes is not defined
    assert metric["primary"]["status"] == "unavailable"


@pytest.mark.parametrize("definition", ["Not final.", "Not the final count."])
def test_negated_finality_does_not_confirm_null_settlement(definition):
    bundle = _metric_bundle(outcomes=[
        {"report_id": "nonfinal", "delivery_id": "d1", "event": "qualified", "count": 4,
         "reported_on": "2026-09-20", "settles_on": None, "measurement_definition": definition},
    ])
    result = compute_ad_scope_metrics(bundle)
    metric = result["metrics"][0]
    assert metric["_evidence_state"]["primary"] == "ambiguous"
    assert metric["primary"]["status"] == "unavailable"
    assert any(r["source_id"] == "nonfinal" and "finality is not established" in r["detail"]
               for r in result["evidence_refs"])


def test_named_replacement_is_supported_but_incidental_or_negated_reconciliation_is_not():
    valid = _metric_bundle(outcomes=[
        {"report_id": "target-report", "delivery_id": "d1", "event": "qualified", "count": 10,
         "reported_on": "2026-09-10", "settles_on": "2026-09-11", "measurement_definition": "Prior snapshot."},
        {"report_id": "corrected-report", "delivery_id": "d1", "event": "qualified", "count": 8,
         "reported_on": "2026-09-12", "settles_on": "2026-09-13",
         "measurement_definition": "Signed reconciliation of target-report correcting the count; final unique outcomes."},
    ])
    valid_metric = compute_ad_scope_metrics(valid)["metrics"][0]
    assert valid_metric["qualifying_outcomes"] == 8
    assert valid_metric["_evidence_state"]["primary"] == "confirmed"

    for wording in ("Reconciliation was mentioned in the audit notes.",
                    "This is not a replacement of old-report; reconciliation was considered only."):
        invalid = _metric_bundle(outcomes=[
            {"report_id": "old-report", "delivery_id": "d1", "event": "qualified", "count": 10,
             "reported_on": "2026-09-10", "settles_on": "2026-09-11", "measurement_definition": "Prior snapshot."},
            {"report_id": "new-report", "delivery_id": "d1", "event": "qualified", "count": 8,
             "reported_on": "2026-09-12", "settles_on": "2026-09-13", "measurement_definition": wording},
        ])
        result = compute_ad_scope_metrics(invalid)
        metric = result["metrics"][0]
        assert metric["_evidence_state"]["primary"] == "ambiguous"
        assert metric["qualifying_outcomes"] is None
        assert {r["source_id"] for r in result["evidence_refs"]} >= {"old-report", "new-report"}


def test_open_review_and_future_settlement_remain_pending():
    bundle = _metric_bundle(outcomes=[
        {"report_id": "open", "delivery_id": "d1", "event": "qualified", "count": None,
         "reported_on": "2026-09-20", "settles_on": "2026-10-02",
         "measurement_definition": "Qualification review still open for this cohort."},
    ])
    metric = compute_ad_scope_metrics(bundle)["metrics"][0]
    assert metric["qualifying_outcomes"] is None
    assert metric["_evidence_state"]["primary"] == "pending"
    assert metric["primary"]["status"] == "pending"
    assert metric["primary"]["value"] is None


def test_null_count_is_not_converted_to_zero_even_if_report_says_final():
    bundle = _metric_bundle(outcomes=[
        {"report_id": "null-final", "delivery_id": "d1", "event": "qualified", "count": None,
         "reported_on": "2026-09-20", "settles_on": None,
         "measurement_definition": "Final unique qualifying outcomes after reconciliation."},
    ])
    metric = compute_ad_scope_metrics(bundle)["metrics"][0]
    assert metric["qualifying_outcomes"] is None
    assert metric["_evidence_state"]["primary"] == "unavailable"
    assert metric["primary"]["status"] == "unavailable"


def test_unresolved_duplicate_snapshots_are_ambiguous_not_latest_wins():
    bundle = _metric_bundle(outcomes=[
        {"report_id": "first", "delivery_id": "d1", "event": "qualified", "count": 10,
         "reported_on": "2026-09-10", "settles_on": None, "measurement_definition": "Snapshot."},
        {"report_id": "later", "delivery_id": "d1", "event": "qualified", "count": 12,
         "reported_on": "2026-09-12", "settles_on": None, "measurement_definition": "Updated export."},
    ])
    result = compute_ad_scope_metrics(bundle)
    metric = result["metrics"][0]
    assert metric["_evidence_state"]["primary"] == "ambiguous"
    assert metric["qualifying_outcomes"] is None
    assert metric["primary"]["status"] == "unavailable"
    assert {r["source_id"] for r in result["evidence_refs"]} >= {"first", "later"}
    assert all("Conflict" in r["detail"] for r in result["evidence_refs"] if r["source_id"] in {"first", "later"})


def test_secondary_null_numerator_is_not_zero_and_does_not_pass_limit():
    bundle = _metric_bundle(secondary=[
        {"report_id": "secondary-null", "delivery_id": "d1", "metric": "bad_rate", "numerator": None,
         "denominator": 20, "window_days": 7, "reported_on": "2026-09-10", "settles_on": "2026-09-11"},
    ])
    metric = compute_ad_scope_metrics(bundle)["metrics"][0]
    assert metric["secondary"]["value"] is None
    assert metric["secondary"]["meets_limit"] is None
    assert metric["secondary"]["status"] == "unavailable"


def test_conflicting_secondary_snapshots_are_not_summed():
    bundle = _metric_bundle(secondary=[
        {"report_id": "s-old", "delivery_id": "d1", "metric": "bad_rate", "numerator": 2,
         "denominator": 20, "window_days": 7, "reported_on": "2026-09-10", "settles_on": "2026-09-11"},
        {"report_id": "s-new", "delivery_id": "d1", "metric": "bad_rate", "numerator": 4,
         "denominator": 20, "window_days": 7, "reported_on": "2026-09-12", "settles_on": "2026-09-13"},
    ])
    result = compute_ad_scope_metrics(bundle)
    metric = result["metrics"][0]
    assert metric["secondary"]["value"] is None
    assert metric["secondary"]["meets_limit"] is None
    assert metric["_evidence_state"]["secondary"] == "ambiguous"
    assert {r["source_id"] for r in result["evidence_refs"]} >= {"s-old", "s-new"}


def test_incompatible_secondary_windows_are_not_pooled():
    deliveries = [
        {"delivery_id": "d1", "ad_id": "a1", "scope_id": "s1", "delivery_date": "2026-09-01", "spend_usd": 10},
        {"delivery_id": "d2", "ad_id": "a1", "scope_id": "s1", "delivery_date": "2026-09-02", "spend_usd": 10},
    ]
    bundle = _metric_bundle(deliveries=deliveries, secondary=[
        {"report_id": "s7", "delivery_id": "d1", "metric": "bad_rate", "numerator": 1,
         "denominator": 10, "window_days": 7, "reported_on": "2026-09-10", "settles_on": "2026-09-11"},
        {"report_id": "s3", "delivery_id": "d2", "metric": "bad_rate", "numerator": 2,
         "denominator": 10, "window_days": 3, "reported_on": "2026-09-10", "settles_on": "2026-09-11"},
    ])
    metric = compute_ad_scope_metrics(bundle)["metrics"][0]
    assert metric["secondary"]["value"] is None
    assert metric["_evidence_state"]["secondary"] == "ambiguous"
    assert {w["window_days"] for w in metric["_secondary_window_results"]} == {3, 7}


def test_compatible_secondary_windows_pool_only_final_counts():
    deliveries = [
        {"delivery_id": "d1", "ad_id": "a1", "scope_id": "s1", "delivery_date": "2026-09-01", "spend_usd": 10},
        {"delivery_id": "d2", "ad_id": "a1", "scope_id": "s1", "delivery_date": "2026-09-02", "spend_usd": 10},
    ]
    bundle = _metric_bundle(deliveries=deliveries, secondary=[
        {"report_id": "s1", "delivery_id": "d1", "metric": "bad_rate", "numerator": 1,
         "denominator": 10, "window_days": 7, "reported_on": "2026-09-10", "settles_on": "2026-09-11"},
        {"report_id": "s2", "delivery_id": "d2", "metric": "bad_rate", "numerator": 2,
         "denominator": 10, "window_days": 7, "reported_on": "2026-09-10", "settles_on": "2026-09-11"},
    ])
    metric = compute_ad_scope_metrics(bundle)["metrics"][0]
    assert metric["secondary"]["value"] == 15.0
    assert metric["secondary"]["meets_limit"] is False
    assert metric["_evidence_state"]["secondary"] == "confirmed"


def test_missing_delivery_secondary_report_does_not_make_partial_rate_look_complete():
    deliveries = [
        {"delivery_id": "d1", "ad_id": "a1", "scope_id": "s1", "delivery_date": "2026-09-01", "spend_usd": 10},
        {"delivery_id": "d2", "ad_id": "a1", "scope_id": "s1", "delivery_date": "2026-09-02", "spend_usd": 10},
    ]
    bundle = _metric_bundle(deliveries=deliveries, secondary=[
        {"report_id": "s1", "delivery_id": "d1", "metric": "bad_rate", "numerator": 0,
         "denominator": 10, "window_days": 7, "reported_on": "2026-09-10", "settles_on": "2026-09-11"},
    ])
    metric = compute_ad_scope_metrics(bundle)["metrics"][0]
    assert metric["secondary"]["value"] is None
    assert metric["secondary"]["meets_limit"] is None
    assert metric["secondary"]["status"] == "unavailable"


@pytest.mark.parametrize("window_days", [None, 0, -7])
def test_missing_or_nonpositive_secondary_window_is_not_confirmed(window_days):
    bundle = _metric_bundle(secondary=[
        {"report_id": f"invalid-window-{window_days}", "delivery_id": "d1", "metric": "bad_rate",
         "numerator": 1, "denominator": 10, "window_days": window_days,
         "reported_on": "2026-09-10", "settles_on": "2026-09-11"},
    ])
    result = compute_ad_scope_metrics(bundle)
    metric = result["metrics"][0]
    assert metric["_evidence_state"]["secondary"] == "unavailable"
    assert metric["secondary"]["value"] is None
    assert metric["secondary"]["meets_limit"] is None
    ref = next(r for r in result["evidence_refs"] if r["source_id"] == f"invalid-window-{window_days}")
    assert "positive reporting window is required" in ref["detail"]


def test_future_replacement_does_not_change_selection_at_earlier_cutoff():
    bundle = _metric_bundle(as_of="2026-09-15", outcomes=[
        {"report_id": "visible", "delivery_id": "d1", "event": "qualified", "count": 5,
         "reported_on": "2026-09-10", "settles_on": "2026-09-12", "measurement_definition": "Settled report."},
        {"report_id": "future-replacement", "delivery_id": "d1", "event": "qualified", "count": 2,
         "reported_on": "2026-09-20", "settles_on": None,
         "measurement_definition": "Signed reconciliation replacing the prior snapshot; final unique outcomes."},
    ])
    result = compute_ad_scope_metrics(bundle)
    metric = result["metrics"][0]
    assert metric["qualifying_outcomes"] == 5
    assert metric["primary"]["value"] == 20.0
    assert metric["_evidence_state"]["primary"] == "confirmed"
    assert any(r["source_id"] == "future-replacement" and "not available by as_of" in r["detail"]
               for r in result["evidence_refs"])


def test_ab_comparison_uses_same_replacement_and_as_of_selection():
    bundle = _metric_bundle(outcomes=[
        {"report_id": "old", "delivery_id": "d1", "event": "qualified", "count": 10,
         "reported_on": "2026-09-10", "settles_on": None, "measurement_definition": "Snapshot."},
        {"report_id": "new", "delivery_id": "d1", "event": "qualified", "count": 8,
         "reported_on": "2026-09-12", "settles_on": None,
         "measurement_definition": "Final reconciliation replacing cumulative snapshot."},
        {"report_id": "future", "delivery_id": "d1", "event": "qualified", "count": 99,
         "reported_on": "2026-10-01", "settles_on": None, "measurement_definition": "Final."},
    ])
    bundle["secondary_reports"] = [
        {"report_id": "sec-old", "delivery_id": "d1", "metric": "bad_rate", "numerator": 1,
         "denominator": 20, "window_days": 7, "reported_on": "2026-09-10", "settles_on": "2026-09-11"},
        {"report_id": "sec-new", "delivery_id": "d1", "metric": "bad_rate", "numerator": 2,
         "denominator": 20, "window_days": 7, "reported_on": "2026-09-12", "settles_on": "2026-09-13"},
    ]
    bundle["ab_tests"] = [{"comparison_id": "c1", "arm_id": "arm-a", "delivery_id": "d1"}]
    comparison = compare_ab_arms(bundle)[0]["arms"]["arm-a"]
    assert comparison["qualifying_outcomes"] == 8
    assert comparison["status"] == "confirmed"
    computed_metric = compute_ad_scope_metrics(bundle)["metrics"][0]
    assert comparison["secondary"]["value"] == computed_metric["secondary"]["value"] is None
    assert comparison["secondary"]["status"] == computed_metric["secondary"]["status"] == "unavailable"
    assert comparison["secondary"]["meets_limit"] is None
    future_ref = next(r for r in comparison["evidence_refs"] if r["source_id"] == "future")
    assert "Excluded" in future_ref["detail"] and "as_of" in future_ref["detail"]


def test_ab_duplicate_assignment_within_arm_counts_delivery_once():
    bundle = _metric_bundle(outcomes=[
        {"report_id": "o1", "delivery_id": "d1", "event": "qualified", "count": 2,
         "reported_on": "2026-09-10", "settles_on": "2026-09-11", "measurement_definition": "Settled."},
    ])
    bundle["ab_tests"] = [
        {"comparison_id": "c1", "arm_id": "arm-a", "delivery_id": "d1"},
        {"comparison_id": "c1", "arm_id": "arm-a", "delivery_id": "d1"},
    ]
    arm = compare_ab_arms(bundle)[0]["arms"]["arm-a"]
    assert arm["delivery_ids"] == ["d1"]
    assert arm["spend_usd"] == 100
    assert arm["qualifying_outcomes"] == 2
    assert arm["cost_per_outcome"] == 50


def test_ab_cross_arm_delivery_assignment_marks_comparison_unavailable():
    bundle = _metric_bundle(outcomes=[
        {"report_id": "o1", "delivery_id": "d1", "event": "qualified", "count": 2,
         "reported_on": "2026-09-10", "settles_on": "2026-09-11", "measurement_definition": "Settled."},
    ])
    bundle["ab_tests"] = [
        {"comparison_id": "c1", "arm_id": "arm-a", "delivery_id": "d1"},
        {"comparison_id": "c1", "arm_id": "arm-b", "delivery_id": "d1"},
    ]
    comparison = compare_ab_arms(bundle)[0]
    assert comparison["evidence_state"] == "ambiguous"
    assert comparison["available"] is False
    for arm in comparison["arms"].values():
        assert arm["status"] == "unavailable"
        assert arm["spend_usd"] is None
        assert arm["qualifying_outcomes"] is None
        assert arm["cost_per_outcome"] is None
    assert any(r["source_id"] == "d1" and "multiple arms" in r["detail"]
               for arm in comparison["arms"].values() for r in arm["evidence_refs"])
