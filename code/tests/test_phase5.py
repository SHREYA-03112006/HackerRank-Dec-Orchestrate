"""Offline Phase 5 tests. All provider and graph calls are local fakes."""
import csv
import json
import sys
from pathlib import Path

import pytest

CODE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE_DIR))

from agent.output_formatter import OUTPUT_COLUMNS, format_decision_row  # noqa: E402
import main as phase5_main  # noqa: E402
from main import (FallbackRecoveryFailed, MeteredProvider, UsageJournal, run_batch,
                  validate_rows)  # noqa: E402
from providers.gemini import GeminiProviderError, ProviderQuotaExhausted  # noqa: E402
from evaluation.main import evaluate_run, _unverified_evidence_refs  # noqa: E402


class FakeProvider:
    def __init__(self, model_env):
        self.model = "gemini-3.5-flash-lite"
        self.source = "mocked_model"
        self.model_env = model_env

    def generate_text(self, prompt):
        return {"allocations": [], "rationale": "mock", "_provider": "gemini", "_model": self.model,
                "_analysis_source": "mocked_model", "_usage": {"calls": 1, "input_tokens": None, "output_tokens": 0}}

    def generate_creative(self, prompt, images):
        return {"_provider": "gemini", "_model": self.model,
                "_analysis_source": "mocked_model", "_usage": {"calls": 1, "input_tokens": 0, "output_tokens": None}}


def _request_csv(path, n):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["case_id", "budget_usd"])
        writer.writeheader()
        for i in range(n):
            writer.writerow({"case_id": f"case_{i}", "budget_usd": "100"})


def _factory(fail_before_call=None, seen=None):
    seen = seen if seen is not None else []

    class Graph:
        def __init__(self, caller):
            self.caller = caller

        def invoke(self, agent_state):
            cid = agent_state.case_id
            seen.append(cid)
            if cid == fail_before_call:
                raise RuntimeError("mock interruption before API call")
            self.caller("mock prompt", {})
            row = format_decision_row(cid, [], 100, [], [], [], [], "No verified evidence; budget remains unallocated.")
            context = {"request": {"as_of": "2026-01-01", "secondary_metric": None}, "scopes": [],
                       "ad_limits": [], "computed_metrics": [], "bundle": {}}
            return {"final_row": row, "trace_events": [{"node": "mock", "details": {"ok": True}}],
                    "usage_records": [{"call_type": "text", "provider": "gemini", "model": "gemini-3.5-flash-lite",
                                       "input_tokens": None, "output_tokens": 0}],
                    "request": context["request"], "bundle": context, "computed_metrics": []}

    def graph_factory(*, llm_caller, vision_client):
        # Capture only the injected text adapter; never call the real provider.
        return Graph(llm_caller)
    return graph_factory, seen


def _run_kwargs(input_path, out, run_dir, *, n, resume=False, graph_factory=None, max_calls=100,
                batch_size=None, recovery_case_ids=None):
    return dict(input_path=input_path, output_path=out, run_dir=run_dir, max_api_calls=max_calls,
                expected_count=n, resume=resume, graph_factory=graph_factory or _factory()[0],
                partial_output_path=out.parent / "partial_output.csv",
                batch_size=batch_size, recovery_case_ids=recovery_case_ids,
                provider_factory=lambda **kw: FakeProvider(kw["model_env"]))


def _decision_graph_factory(*, llm_caller, vision_client):
    class DecisionGraph:
        def invoke(self, agent_state):
            cid = agent_state.case_id
            try:
                llm_caller("mock prompt", {})
                rationale = "Gemini generated conservative plan; evidence did not support spend."
            except Exception:
                rationale = "DETERMINISTIC FALLBACK (Gemini unavailable): no verified allocation."
            row = format_decision_row(cid, [], 100, [], [], [], [], rationale)
            context = {"request": {"as_of": "2026-01-01", "secondary_metric": None}, "scopes": [],
                       "ad_limits": [], "computed_metrics": [], "bundle": {}}
            return {"final_row": row, "trace_events": [{"node": "mock", "details": {"ok": True}}],
                    "usage_records": [], "request": context["request"], "bundle": context,
                    "computed_metrics": []}
    return DecisionGraph()


class FailingProvider(FakeProvider):
    def generate_text(self, prompt):
        raise GeminiProviderError("ConnectError", None, "NETWORK_ERROR")


def test_dry_run_has_zero_calls_and_writes_nothing(tmp_path):
    inp = tmp_path / "requests.csv"
    _request_csv(inp, 2)
    result = run_batch(inp, tmp_path / "output.csv", tmp_path / "run", max_api_calls=0, dry_run=True, expected_count=2)
    assert result == {"dry_run": True, "cases": 2, "api_calls": 0}
    assert not (tmp_path / "run").exists()
    assert not (tmp_path / "output.csv").exists()


def test_batch_coverage_sequential_checkpoint_and_scored_trace(tmp_path):
    inp, out, run_dir = tmp_path / "requests.csv", tmp_path / "output.csv", tmp_path / "run"
    _request_csv(inp, 3)
    seen = []
    graph, _ = _factory(seen=seen)
    result = run_batch(**_run_kwargs(inp, out, run_dir, n=3, graph_factory=graph))
    assert result["complete"] and result["cases"] == 3 and result["api_calls"] == 3
    assert seen == ["case_0", "case_1", "case_2"]
    assert len(list((run_dir / "traces").glob("*.json"))) == 3
    assert json.loads((run_dir / "traces" / "case_0.json").read_text())["trace_type"] == "scored_agent_trace"
    with out.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert [r["case_id"] for r in rows] == ["case_0", "case_1", "case_2"]
    assert out.read_bytes().count(b"\r\n") == 0
    assert out.read_bytes().startswith(b"case_id,allocations_json,")
    assert not (tmp_path / "partial_output.csv").exists()
    status = json.loads((run_dir / "run_status.json").read_text())
    assert status["status"] == "COMPLETE" and status["completed_count"] == 3


def test_resume_skips_completed_cases_and_refuses_duplicate_checkpoint(tmp_path):
    inp, out, run_dir = tmp_path / "requests.csv", tmp_path / "output.csv", tmp_path / "run"
    _request_csv(inp, 3)
    first_seen = []
    first_graph, _ = _factory(fail_before_call="case_1", seen=first_seen)
    with pytest.raises(RuntimeError):
        run_batch(**_run_kwargs(inp, out, run_dir, n=3, graph_factory=first_graph))
    assert first_seen == ["case_0", "case_1"]
    capped_seen = []
    capped_graph, _ = _factory(seen=capped_seen)
    with pytest.raises(Exception, match="API-call budget exhausted"):
        run_batch(**_run_kwargs(inp, out, run_dir, n=3, graph_factory=capped_graph, resume=True, max_calls=1))
    assert capped_seen == ["case_1"]
    assert sum(x["event"] == "call_started" for x in UsageJournal.read(run_dir / "usage.jsonl")) == 1
    second_seen = []
    second_graph, _ = _factory(seen=second_seen)
    run_batch(**_run_kwargs(inp, out, run_dir, n=3, graph_factory=second_graph, resume=True, max_calls=10))
    assert second_seen == ["case_1", "case_2"]
    assert not (tmp_path / "partial_output.csv").exists()
    assert json.loads((run_dir / "run_status.json").read_text())["status"] == "COMPLETE"
    # A completed output is immutable.
    with pytest.raises(FileExistsError):
        run_batch(**_run_kwargs(inp, out, run_dir, n=3, graph_factory=second_graph, resume=True))
    with (run_dir / "cases.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(json.loads((run_dir / "cases.jsonl").read_text().splitlines()[0])) + "\n")
    with pytest.raises(ValueError, match="[Dd]uplicate"):
        run_batch(**_run_kwargs(inp, tmp_path / "other.csv", run_dir, n=3, graph_factory=second_graph, resume=True))


def test_resume_refuses_changed_model_before_invoking_graph(tmp_path):
    inp, out, run_dir = tmp_path / "requests.csv", tmp_path / "output.csv", tmp_path / "run"
    _request_csv(inp, 2)
    partial_graph, _ = _factory(fail_before_call="case_1")
    with pytest.raises(RuntimeError):
        run_batch(**_run_kwargs(inp, out, run_dir, n=2, graph_factory=partial_graph))
    resumed_seen = []
    resumed_graph, _ = _factory(seen=resumed_seen)

    def changed_provider(**kwargs):
        provider = FakeProvider(kwargs["model_env"])
        provider.model = "gemini-3.1-flash-lite"
        return provider

    args = _run_kwargs(inp, out, run_dir, n=2, graph_factory=resumed_graph, resume=True)
    args["provider_factory"] = changed_provider
    with pytest.raises(ValueError, match="model differs"):
        run_batch(**args)
    assert resumed_seen == []


def test_resume_stops_on_unmatched_call_intent(tmp_path):
    inp, out, run_dir = tmp_path / "requests.csv", tmp_path / "output.csv", tmp_path / "run"
    _request_csv(inp, 2)
    partial, _ = _factory(fail_before_call="case_1")
    with pytest.raises(RuntimeError):
        run_batch(**_run_kwargs(inp, out, run_dir, n=2, graph_factory=partial))
    journal = UsageJournal(run_dir / "usage.jsonl", 10)
    journal.start("case_1", "text", "gemini-3.5-flash-lite")
    invoked = []
    graph, _ = _factory(seen=invoked)
    args = _run_kwargs(inp, out, run_dir, n=2, graph_factory=graph, resume=True)
    args["provider_factory"] = lambda **kw: pytest.fail("uncertain request must stop before provider setup")
    with pytest.raises(RuntimeError, match="uncertain outcome"):
        run_batch(**args)
    assert invoked == []


def test_call_budget_is_reserved_before_model_request(tmp_path):
    inp, out, run_dir = tmp_path / "requests.csv", tmp_path / "output.csv", tmp_path / "run"
    _request_csv(inp, 2)
    seen = []
    graph, _ = _factory(seen=seen)
    with pytest.raises(Exception, match="API-call budget exhausted"):
        run_batch(**_run_kwargs(inp, out, run_dir, n=2, graph_factory=graph, max_calls=1))
    assert seen == ["case_0", "case_1"]
    events = UsageJournal.read(run_dir / "usage.jsonl")
    assert sum(x["event"] == "call_started" for x in events) == 1
    assert not out.exists()
    partial = tmp_path / "partial_output.csv"
    with partial.open(encoding="utf-8", newline="") as f:
        partial_rows = list(csv.DictReader(f))
    assert [row["case_id"] for row in partial_rows] == ["case_0"]
    assert list(partial_rows[0]) == OUTPUT_COLUMNS
    assert json.loads((run_dir / "run_status.json").read_text())["status"] == "INCOMPLETE"


def test_usage_journal_keeps_unavailable_distinct_from_explicit_zero(tmp_path):
    journal = UsageJournal(tmp_path / "usage.jsonl", 2)
    journal.start("case", "text", "model")
    call_id = journal.records[-1]["call_id"]
    journal.finish("case", "text", "model", call_id, {"input_tokens": None, "output_tokens": 0})
    row = [x for x in UsageJournal.read(journal.path) if x["event"] == "call_finished"][0]
    assert row["input_tokens"] is None
    assert row["output_tokens"] == 0


def test_metered_vision_request_records_type_model_and_tokens_without_payload(tmp_path):
    journal = UsageJournal(tmp_path / "usage.jsonl", 1)
    provider = FakeProvider("VISION_MODEL")
    meter = MeteredProvider(provider, journal, lambda: "case_vision", "vision")
    meter.generate_creative("private prompt", [{"reference": "private.jpg", "data": b"image bytes"}])
    records = UsageJournal.read(journal.path)
    started = next(x for x in records if x["event"] == "call_started")
    finished = next(x for x in records if x["event"] == "call_finished")
    assert started["call_type"] == "vision"
    assert started["provider"] == "gemini"
    assert finished["input_tokens"] == 0
    assert finished["output_tokens"] is None
    serialized = journal.path.read_text(encoding="utf-8")
    assert "private prompt" not in serialized and "image bytes" not in serialized


def test_csv_validation_rejects_missing_coverage_invalid_json_and_budget(tmp_path):
    row = format_decision_row("a", [], 90, [], [], [], [], "safe")
    validate_rows([row], ["a"], {"a": {"budget_usd": 90}})
    with pytest.raises(ValueError, match="cover"):
        validate_rows([row], ["b"], {"a": {"budget_usd": 90}})
    malformed = dict(row, allocations_json="not-json")
    with pytest.raises(json.JSONDecodeError):
        validate_rows([malformed], ["a"], {"a": {"budget_usd": 90}})
    spend = format_decision_row("a", [{"allocation_usd": 100}], 0, [], [], [], [], "bad")
    with pytest.raises(ValueError, match="Invalid allocation"):
        validate_rows([spend], ["a"], {"a": {"budget_usd": 90}})


@pytest.mark.parametrize("column", [
    "allocations_json", "decision_metrics_json", "creative_recommendations_json",
    "comparisons_json", "evidence_refs_json",
])
def test_json_arrays_require_object_elements(tmp_path, column):
    row = format_decision_row("a", [], 0, [], [], [], [], "safe")
    with pytest.raises(ValueError, match="JSON object"):
        validate_rows([dict(row, **{column: "[1]"})], ["a"])


def test_metric_status_uses_official_vocabulary(tmp_path):
    metric = {"ad_variant_id": "ad", "scope_id": "scope",
              "primary": {"name": "primary", "value": 0, "unit": "count", "status": "confirmed"},
              "secondary": {"name": "secondary", "value": None, "unit": "percent", "status": "unavailable"}}
    row = format_decision_row("a", [], 0, [metric], [], [], [], "safe")
    validate_rows([row], ["a"])
    invalid = dict(metric, primary={**metric["primary"], "status": "settled"})
    invalid_row = format_decision_row("a", [], 0, [invalid], [], [], [], "safe")
    with pytest.raises(ValueError, match="metric status"):
        validate_rows([invalid_row], ["a"])


def test_duplicate_allocations_are_aggregated_before_scope_and_ad_caps():
    metric = {"ad_variant_id": "ad1", "scope_id": "scope1",
              "primary": {"name": "cost", "value": 4, "unit": "USD", "status": "confirmed"},
              "secondary": {"name": None, "value": None, "unit": "percent", "status": "unavailable",
                            "operator": None, "limit": None, "meets_limit": None}}
    allocations = [
        {"ad_variant_id": "ad1", "scope": {"scope_id": "scope1"}, "allocation_usd": 60},
        {"ad_variant_id": "ad1", "scope": {"scope_id": "scope1"}, "allocation_usd": 60},
    ]
    row = format_decision_row("a", allocations, 0, [metric], [], [], [], "safe")
    context = {"a": {"budget_usd": 120, "request": {},
              "scopes": [{"scope_id": "scope1", "eligible": 1, "max_spend_usd": 100}],
              "ad_limits": [{"ad_id": "ad1", "scope_id": "scope1", "max_spend_usd": 100}],
              "computed_metrics": [metric]}}
    with pytest.raises(ValueError, match="Scope cap exceeded"):
        validate_rows([row], ["a"], context)


def test_evaluator_evidence_reference_lookup_uses_captured_records():
    context = {"request": {"campaign_id": "camp1"}, "scopes": [], "ad_limits": [],
               "bundle": {"ads": [{"ad_id": "ad1", "media_path": "media/a.jpg\nmedia/b.jpg"}],
                          "outcomes": [{"report_id": "outcome1"}]}}
    row = {"evidence_refs_json": json.dumps([
        {"source_id": "campaign_brief:camp1"}, {"source_id": "ad1"},
        {"source_id": "media/b.jpg"}, {"source_id": "outcome1"}, {"source_id": "missing-report"},
    ])}
    assert _unverified_evidence_refs(row, context) == ["missing-report"]


def test_offline_evaluator_has_one_verdict_per_case_and_usage(tmp_path):
    inp, out, run_dir, reports = (tmp_path / "requests.csv", tmp_path / "output.csv", tmp_path / "run", tmp_path / "reports")
    _request_csv(inp, 500)
    graph, _ = _factory()
    result = None
    resume = False
    for _ in range(25):
        result = run_batch(**_run_kwargs(inp, out, run_dir, n=500, graph_factory=graph,
                                         max_calls=600, batch_size=20, resume=resume))
        if result["complete"]:
            break
        resume = True
    assert result and result["complete"]
    result = evaluate_run(run_dir, inp, out, report_dir=reports)
    assert result["cases"] == 500
    evaluation = (reports / "evaluation.md").read_text(encoding="utf-8")
    assert evaluation.count("| case_") - evaluation.count("| case_id |") == 500
    usage = (reports / "usage_report.md").read_text(encoding="utf-8")
    assert "Text calls: 500" in usage
    assert "Input tokens: unavailable" in usage
    assert "Output tokens: 0" in usage
    assert "Average input tokens per request across all 500 requests: unavailable" in usage
    assert "Average output tokens per request across all 500 requests: 0.0" in usage
    assert "Estimated total cost: unavailable" in usage
    assert "Estimated cost per request: unavailable" in usage
    with pytest.raises(FileExistsError):
        evaluate_run(run_dir, inp, out, report_dir=reports)


def _seed_fallback_run(tmp_path, n=2):
    inp, out, run_dir = tmp_path / "requests.csv", tmp_path / "output.csv", tmp_path / "run"
    _request_csv(inp, n)
    args = _run_kwargs(inp, out, run_dir, n=n, graph_factory=_decision_graph_factory,
                       max_calls=20, batch_size=1)
    args["provider_factory"] = lambda **kw: FailingProvider(kw["model_env"])
    result = run_batch(**args)
    assert result["failed_count"] == 1
    return inp, out, run_dir


def test_deterministic_fallback_is_failed_and_excluded_from_partial(tmp_path):
    inp, out, run_dir = _seed_fallback_run(tmp_path)
    cases_path = run_dir / "cases.jsonl"
    assert not cases_path.exists() or not cases_path.read_text(encoding="utf-8").strip()
    assert list(csv.DictReader((tmp_path / "partial_output.csv").open(encoding="utf-8", newline=""))) == []
    failed = [json.loads(line) for line in (run_dir / "failed_cases.jsonl").read_text(encoding="utf-8").splitlines()]
    assert failed[0]["failure_type"] == "deterministic_fallback"
    assert failed[0]["case_id"] == "case_0"
    assert (run_dir / failed[-1]["trace_path"]).exists()
    assert not out.exists()

    # Resume defers the failed case and never invokes it again.
    seen = []
    graph, _ = _factory(seen=seen)
    second = run_batch(**_run_kwargs(inp, out, run_dir, n=2, resume=True,
                                     graph_factory=graph, max_calls=20, batch_size=1))
    assert second["complete"] is False
    assert seen == ["case_1"]
    assert [row["case_id"] for row in csv.DictReader((tmp_path / "partial_output.csv").open(encoding="utf-8", newline=""))] == ["case_1"]


def test_api_failure_is_recorded_once_then_later_cases_continue(tmp_path):
    inp, out, run_dir = tmp_path / "requests.csv", tmp_path / "output.csv", tmp_path / "run"
    _request_csv(inp, 3)
    calls = {"count": 0}

    class FailFirstProvider(FakeProvider):
        def generate_text(self, prompt):
            calls["count"] += 1
            if calls["count"] == 1:
                raise GeminiProviderError("ConnectError", None, "NETWORK_ERROR")
            return super().generate_text(prompt)

    seen = []
    graph = _decision_graph_factory
    args = _run_kwargs(inp, out, run_dir, n=3, graph_factory=graph, max_calls=10, batch_size=20)
    args["provider_factory"] = lambda **kw: FailFirstProvider(kw["model_env"])
    result = run_batch(**args)
    assert result["successful_count"] == 2 and result["failed_count"] == 1
    assert calls["count"] == 3
    failed = [json.loads(line) for line in (run_dir / "failed_cases.jsonl").read_text(encoding="utf-8").splitlines()]
    assert failed[-1]["case_id"] == "case_0" and failed[-1]["status_category"] == "NETWORK_ERROR"
    assert len([x for x in UsageJournal.read(run_dir / "usage.jsonl") if x["event"] == "call_started"]) == 3
    partial = list(csv.DictReader((tmp_path / "partial_output.csv").open(encoding="utf-8", newline="")))
    assert [row["case_id"] for row in partial] == ["case_1", "case_2"]

    resumed_seen = []
    resumed_graph, _ = _factory(seen=resumed_seen)
    args = _run_kwargs(inp, out, run_dir, n=3, resume=True, graph_factory=resumed_graph,
                       max_calls=10, batch_size=20)
    args["provider_factory"] = lambda **kw: pytest.fail("terminal failed cases must not trigger another API call")
    again = run_batch(**args)
    assert again["successful_count"] == 2 and again["failed_count"] == 1
    assert resumed_seen == []


def test_quota_exhaustion_stops_batch_and_preserves_prior_success(tmp_path):
    inp, out, run_dir = tmp_path / "requests.csv", tmp_path / "output.csv", tmp_path / "run"
    _request_csv(inp, 3)
    first_graph, _ = _factory()
    first = run_batch(**_run_kwargs(inp, out, run_dir, n=3, graph_factory=first_graph,
                                    max_calls=10, batch_size=1))
    assert first["successful_count"] == 1
    successful_trace = run_dir / "traces" / "case_0.json"
    original_trace = successful_trace.read_bytes()
    assert [r["case_id"] for r in csv.DictReader((tmp_path / "partial_output.csv").open(encoding="utf-8", newline=""))] == ["case_0"]

    class QuotaProvider(FakeProvider):
        requests = 0

        def generate_text(self, prompt):
            type(self).requests += 1
            raise ProviderQuotaExhausted("ClientError", 429, "RESOURCE_EXHAUSTED")

    invoked = []

    class QuotaGraph:
        def __init__(self, caller):
            self.caller = caller

        def invoke(self, agent_state):
            invoked.append(agent_state.case_id)
            self.caller("mock prompt", {})
            raise AssertionError("quota exception must escape the graph")

    def graph_factory(*, llm_caller, vision_client):
        return QuotaGraph(llm_caller)

    quota_args = _run_kwargs(inp, out, run_dir, n=3, resume=True,
                             graph_factory=graph_factory, max_calls=10, batch_size=3)
    quota_args["provider_factory"] = lambda **kw: QuotaProvider(kw["model_env"])
    result = run_batch(**quota_args)
    assert result["stop_reason"] == "quota_exhausted"
    assert result["stopped_case_id"] == "case_1"
    assert invoked == ["case_1"]
    assert QuotaProvider.requests == 1
    assert successful_trace.read_bytes() == original_trace
    assert [r["case_id"] for r in csv.DictReader((tmp_path / "partial_output.csv").open(encoding="utf-8", newline=""))] == ["case_0"]
    latest_failure = [json.loads(line) for line in (run_dir / "failed_cases.jsonl").read_text(encoding="utf-8").splitlines()][-1]
    assert latest_failure["case_id"] == "case_1"
    assert latest_failure["failure_type"] == "quota_exhausted"
    assert latest_failure["status_category"] == "RESOURCE_EXHAUSTED"
    starts = [row for row in UsageJournal.read(run_dir / "usage.jsonl") if row["event"] == "call_started"]
    assert len(starts) == 2  # one successful case call and exactly one quota-failed call
    assert json.loads((run_dir / "run_status.json").read_text(encoding="utf-8"))["status"] == "INCOMPLETE"

    recovery_args = _run_kwargs(inp, out, run_dir, n=3, resume=True, max_calls=10,
                                recovery_case_ids=["case_1"])
    recovery_args["provider_factory"] = lambda **kw: pytest.fail("quota failure must not be retried")
    with pytest.raises(ValueError, match="quota and cannot be retried"):
        run_batch(**recovery_args)


def _partial_row(case_id):
    return format_decision_row(case_id, [], 100, [], [], [], [], "Verified mock result.")


def test_partial_csv_retries_transient_windows_replace_lock(tmp_path, monkeypatch):
    target = tmp_path / "partial_output.csv"
    target.write_bytes(b"old contents\n")
    old_replace = phase5_main.os.replace
    attempts = []

    def flaky_replace(src, dst):
        attempts.append((Path(src), Path(dst)))
        if len(attempts) < 3:
            assert target.read_bytes() == b"old contents\n"
            raise PermissionError("transient Windows sharing lock")
        return old_replace(src, dst)

    monkeypatch.setattr(phase5_main.os, "replace", flaky_replace)
    monkeypatch.setattr(phase5_main.time, "sleep", lambda seconds: None)
    phase5_main._refresh_partial_output(target, [_partial_row("case_0")])
    assert len(attempts) == 3
    assert list(csv.DictReader(target.open(encoding="utf-8", newline="")))[0]["case_id"] == "case_0"
    assert not list(tmp_path.glob("partial_output.csv.*.tmp"))


def test_partial_csv_replace_failure_preserves_old_and_new_temp(tmp_path, monkeypatch):
    target = tmp_path / "partial_output.csv"
    target.write_bytes(b"previous valid partial\n")
    attempts = []

    def locked_replace(src, dst):
        attempts.append(Path(src))
        assert target.read_bytes() == b"previous valid partial\n"
        raise PermissionError("persistent Windows sharing lock")

    monkeypatch.setattr(phase5_main.os, "replace", locked_replace)
    monkeypatch.setattr(phase5_main.time, "sleep", lambda seconds: None)
    with pytest.raises(phase5_main.PartialOutputReplaceError) as error:
        phase5_main._refresh_partial_output(target, [_partial_row("case_7")])
    assert len(attempts) == phase5_main.PARTIAL_REPLACE_ATTEMPTS
    assert target.read_bytes() == b"previous valid partial\n"
    assert error.value.attempts == phase5_main.PARTIAL_REPLACE_ATTEMPTS
    assert error.value.temp_path.exists()
    assert list(csv.DictReader(error.value.temp_path.open(encoding="utf-8", newline="")))[0]["case_id"] == "case_7"


def test_invalid_existing_checkpoint_is_quarantined_and_resume_continues(tmp_path):
    inp, out, run_dir = tmp_path / "requests.csv", tmp_path / "output.csv", tmp_path / "run"
    _request_csv(inp, 3)
    first_graph, _ = _factory()
    run_batch(**_run_kwargs(inp, out, run_dir, n=3, graph_factory=first_graph,
                            max_calls=10, batch_size=1))
    invalid = format_decision_row("case_1", [], 100, [], ["raw recommendation string"], [], [], "bad schema")
    context = {"budget_usd": 100, "request": {"secondary_metric": None}, "scopes": [],
               "ad_limits": [], "computed_metrics": [], "bundle": {}}
    trace_path = run_dir / "traces" / "case_1.json"
    trace_path.parent.mkdir(parents=True, exist_ok=True)
    trace_path.write_text(json.dumps({"case_id": "case_1", "trace_type": "scored_agent_trace",
                                      "final_row": invalid}), encoding="utf-8")
    checkpoint_line = json.dumps({"case_id": "case_1", "row": invalid, "validation_context": context,
                                  "revision": 1, "trace_path": "traces/case_1.json"}, separators=(",", ":"))
    with (run_dir / "cases.jsonl").open("a", encoding="utf-8") as f:
        f.write(checkpoint_line + "\n")
    original_trace = trace_path.read_bytes()

    seen = []
    graph, _ = _factory(seen=seen)
    result = run_batch(**_run_kwargs(inp, out, run_dir, n=3, resume=True,
                                    graph_factory=graph, max_calls=10, batch_size=20))
    assert seen == ["case_2"]
    assert result["successful_count"] == 2 and result["quarantined_count"] == 1
    assert trace_path.read_bytes() == original_trace
    quarantined = [json.loads(line) for line in (run_dir / "quarantined_cases.jsonl").read_text(encoding="utf-8").splitlines()]
    assert quarantined[0]["case_id"] == "case_1"
    partial = list(csv.DictReader((tmp_path / "partial_output.csv").open(encoding="utf-8", newline="")))
    assert [row["case_id"] for row in partial] == ["case_0", "case_2"]
    status = json.loads((run_dir / "run_status.json").read_text(encoding="utf-8"))
    assert status["successful_count"] == 2 and status["quarantined_count"] == 1
    assert not out.exists()


def test_new_invalid_recommendation_is_quarantined_before_checkpoint_and_not_retried(tmp_path):
    inp, out, run_dir = tmp_path / "requests.csv", tmp_path / "output.csv", tmp_path / "run"
    _request_csv(inp, 2)
    seen = []

    class MixedSchemaGraph:
        def __init__(self, caller):
            self.caller = caller

        def invoke(self, agent_state):
            cid = agent_state.case_id
            seen.append(cid)
            self.caller("mock prompt", {})
            recommendations = ["unstructured recommendation"] if cid == "case_0" else []
            row = format_decision_row(cid, [], 100, [], recommendations, [], [], "mock result")
            context = {"request": {"secondary_metric": None}, "scopes": [], "ad_limits": [],
                       "computed_metrics": [], "bundle": {}}
            return {"final_row": row, "trace_events": [], "usage_records": [],
                    "request": context["request"], "bundle": context, "computed_metrics": []}

    def graph_factory(*, llm_caller, vision_client):
        return MixedSchemaGraph(llm_caller)

    result = run_batch(**_run_kwargs(inp, out, run_dir, n=2, graph_factory=graph_factory,
                                    max_calls=10, batch_size=20))
    assert seen == ["case_0", "case_1"]
    assert result["successful_count"] == 1 and result["quarantined_count"] == 1
    checkpoint_ids = [json.loads(line)["case_id"] for line in (run_dir / "cases.jsonl").read_text(encoding="utf-8").splitlines()]
    assert checkpoint_ids == ["case_1"]
    quarantined = [json.loads(line) for line in (run_dir / "quarantined_cases.jsonl").read_text(encoding="utf-8").splitlines()]
    assert quarantined[0]["case_id"] == "case_0"
    assert json.loads(quarantined[0]["raw_row"]["creative_recommendations_json"]) == ["unstructured recommendation"]
    assert (run_dir / quarantined[0]["trace_path"]).exists()
    partial = list(csv.DictReader((tmp_path / "partial_output.csv").open(encoding="utf-8", newline="")))
    assert [row["case_id"] for row in partial] == ["case_1"]
    assert not out.exists()

    again = run_batch(**_run_kwargs(inp, out, run_dir, n=2, resume=True, graph_factory=graph_factory,
                                   max_calls=10, batch_size=20))
    assert again["complete"] is False and seen == ["case_0", "case_1"]


def test_sequential_batches_keep_cumulative_budget_and_skip_completed(tmp_path):
    inp, out, run_dir = tmp_path / "requests.csv", tmp_path / "output.csv", tmp_path / "run"
    _request_csv(inp, 4)
    first_seen = []
    first_graph, _ = _factory(seen=first_seen)
    first = run_batch(**_run_kwargs(inp, out, run_dir, n=4, graph_factory=first_graph,
                                    max_calls=10, batch_size=2))
    assert not first["complete"] and first["cases"] == 2
    assert first["api_calls"] == 2 and first["api_calls_remaining"] == 8
    assert first_seen == ["case_0", "case_1"]
    status = json.loads((run_dir / "run_status.json").read_text(encoding="utf-8"))
    assert status["successful_count"] == 2 and status["skipped_count"] == 2
    assert len(list(csv.DictReader((tmp_path / "partial_output.csv").open(encoding="utf-8", newline="")))) == 2

    second_seen = []
    second_graph, _ = _factory(seen=second_seen)
    second = run_batch(**_run_kwargs(inp, out, run_dir, n=4, resume=True,
                                     graph_factory=second_graph, max_calls=10, batch_size=1))
    assert not second["complete"] and second["cases"] == 3
    assert second["api_calls"] == 3 and second["api_calls_remaining"] == 7
    assert second_seen == ["case_2"]

    final_seen = []
    final_graph, _ = _factory(seen=final_seen)
    final = run_batch(**_run_kwargs(inp, out, run_dir, n=4, resume=True,
                                    graph_factory=final_graph, max_calls=10, batch_size=1))
    assert final["complete"] and final["api_calls"] == 4
    assert final["api_calls_remaining"] == 6
    assert final_seen == ["case_3"]
    assert not (tmp_path / "partial_output.csv").exists()


def test_resume_refuses_to_raise_persisted_cumulative_call_cap(tmp_path):
    inp, out, run_dir = tmp_path / "requests.csv", tmp_path / "output.csv", tmp_path / "run"
    _request_csv(inp, 2)
    graph, _ = _factory()
    first = run_batch(**_run_kwargs(inp, out, run_dir, n=2, graph_factory=graph,
                                    max_calls=3, batch_size=1))
    assert first["api_calls"] == 1
    assert json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))["max_api_calls"] == 3

    args = _run_kwargs(inp, out, run_dir, n=2, resume=True, max_calls=4)
    args["provider_factory"] = lambda **kw: pytest.fail("raised cap must be rejected before provider setup")
    with pytest.raises(ValueError, match="cap cannot be increased"):
        run_batch(**args)


def test_batch_size_cannot_exceed_twenty(tmp_path):
    inp = tmp_path / "requests.csv"
    _request_csv(inp, 21)
    with pytest.raises(ValueError, match="between 1 and 20"):
        run_batch(**_run_kwargs(inp, tmp_path / "output.csv", tmp_path / "run",
                                n=21, batch_size=21))
    assert not (tmp_path / "run").exists()
