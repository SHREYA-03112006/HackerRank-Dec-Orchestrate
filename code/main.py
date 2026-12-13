"""Sequential, checkpointed Phase 5 runner. Importing this module never calls an API."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional

from dotenv import load_dotenv

CODE_DIR = Path(__file__).resolve().parent
ROOT = CODE_DIR.parent
sys.path.insert(0, str(CODE_DIR))
load_dotenv(CODE_DIR / ".env")

from agent.output_formatter import OUTPUT_COLUMNS  # noqa: E402
from agent.state import APICallBudgetExceeded, AgentState  # noqa: E402
from providers.gemini import GeminiProviderError, ProviderQuotaExhausted, get_gemini_provider  # noqa: E402
from agent.graph import build_agent_graph  # noqa: E402

METRIC_STATUSES = {"confirmed", "pending", "unavailable", "partial_window", "projected"}
JSON_ARRAY_COLUMNS = (
    "allocations_json", "decision_metrics_json", "creative_recommendations_json",
    "comparisons_json", "evidence_refs_json",
)


class UsageJournal:
    """Append-only API accounting. A started call consumes budget even after a crash."""
    def __init__(self, path: Path, maximum: int):
        self.path, self.maximum = path, maximum
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.records = self.read(path)
        self.calls = sum(1 for r in self.records if r.get("event") == "call_started")

    @staticmethod
    def read(path: Path) -> List[Dict[str, Any]]:
        if not path.exists():
            return []
        rows = []
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rows.append(json.loads(line))
        return rows

    def append(self, item: Dict[str, Any]) -> None:
        item = {"at": datetime.now(timezone.utc).isoformat(), **item}
        with self.path.open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(item, separators=(",", ":"), ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())
        self.records.append(item)

    def start(self, case_id: str, kind: str, model: str) -> int:
        if self.calls >= self.maximum:
            raise APICallBudgetExceeded(f"API-call budget exhausted ({self.maximum}).")
        self.calls += 1
        call_id = self.calls
        self.append({"event": "call_started", "case_id": case_id, "call_type": kind,
                     "provider": "gemini", "model": model, "call_id": call_id})
        return call_id

    def finish(self, case_id: str, kind: str, model: str, call_id: int,
               usage: Optional[Dict[str, Any]], error: Optional[Exception] = None) -> None:
        safe = {}
        if isinstance(error, GeminiProviderError):
            safe = {"exception_class": error.exception_class, "http_status_code": error.http_status_code,
                    "status_category": error.google_status_category}
        self.append({"event": "call_finished", "case_id": case_id, "call_id": call_id, "call_type": kind,
                     "provider": "gemini", "model": model, "success": error is None,
                     "input_tokens": (usage or {}).get("input_tokens"),
                     "output_tokens": (usage or {}).get("output_tokens"), **safe})


class MeteredProvider:
    def __init__(self, provider: Any, journal: UsageJournal, case_id: Callable[[], str], call_type: str):
        self.provider, self.journal, self.case_id, self.call_type = provider, journal, case_id, call_type
        self.model = provider.model
        self.source = provider.source

    def _call(self, method: str, *args: Any) -> Dict[str, Any]:
        cid = self.case_id()
        call_id = self.journal.start(cid, self.call_type, self.model)
        try:
            response = getattr(self.provider, method)(*args)
        except Exception as exc:
            self.journal.finish(cid, self.call_type, self.model, call_id, None, exc)
            raise
        self.journal.finish(cid, self.call_type, self.model, call_id, response.get("_usage"))
        return response

    def generate_text(self, prompt: str) -> Dict[str, Any]:
        return self._call("generate_text", prompt)

    def generate_creative(self, prompt: str, images: list[dict[str, Any]]) -> Dict[str, Any]:
        return self._call("generate_creative", prompt, images)


def read_requests(path: Path, expected_count: Optional[int] = 500) -> List[Dict[str, Any]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    ids = [str(r.get("case_id", "")).strip() for r in rows]
    if not rows or any(not x for x in ids) or len(ids) != len(set(ids)):
        raise ValueError("Input must contain non-empty unique case_id values.")
    if expected_count is not None and len(rows) != expected_count:
        raise ValueError(f"Expected {expected_count} input cases, found {len(rows)}.")
    return rows


def _write_json_new(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())


def _write_json_replace(path: Path, data: Any) -> None:
    """Atomically persist a run manifest update without touching checkpoints or journals."""
    temp = path.with_name(path.name + ".tmp")
    with temp.open("w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(temp, path)


def _assert_no_uncertain_calls(path: Path) -> None:
    """Fail closed when a request intent has no durable completion record."""
    records = UsageJournal.read(path)
    started = {r.get("call_id") for r in records if r.get("event") == "call_started"}
    finished = {r.get("call_id") for r in records if r.get("event") == "call_finished"}
    if None in started or started - finished:
        raise RuntimeError("Resume stopped: an API request has an uncertain outcome; inspect the usage journal before continuing.")


def validate_rows(rows: List[Dict[str, Any]], expected_ids: Iterable[str], context: Optional[Dict[str, Dict[str, Any]]] = None) -> None:
    expected = list(expected_ids)
    got = [str(r.get("case_id", "")) for r in rows]
    if len(got) != len(set(got)) or set(got) != set(expected) or len(got) != len(expected):
        raise ValueError("Output case IDs must uniquely cover every input case.")
    for row in rows:
        if list(row) != OUTPUT_COLUMNS:
            raise ValueError(f"Output schema mismatch for {row.get('case_id')}.")
        cells = {}
        for key in OUTPUT_COLUMNS[1:]:
            if key.endswith("_json"):
                cells[key] = json.loads(row[key])
        for key in JSON_ARRAY_COLUMNS:
            if not isinstance(cells[key], list):
                raise ValueError(f"{key} must contain a JSON array.")
            if any(not isinstance(item, dict) for item in cells[key]):
                raise ValueError(f"Every item in {key} must be a JSON object.")
        for metric in cells["decision_metrics_json"]:
            for metric_kind in ("primary", "secondary"):
                metric_value = metric.get(metric_kind)
                status = metric_value.get("status") if isinstance(metric_value, dict) else None
                if status not in METRIC_STATUSES:
                    raise ValueError(f"Invalid or missing {metric_kind} metric status for {row['case_id']}.")
        budget = float((context or {}).get(row["case_id"], {}).get("budget_usd", 0) or 0)
        unallocated = float(row["unallocated_budget_usd"])
        allocations = cells["allocations_json"]
        amounts = [float(a["allocation_usd"]) for a in allocations]
        if any(a < 0 for a in amounts) or sum(amounts) > budget + 0.011:
            raise ValueError(f"Invalid allocation constraints for {row['case_id']}.")
        if context and abs(sum(amounts) + unallocated - budget) > 0.011:
            raise ValueError(f"Budget is not conserved for {row['case_id']}.")
        if any(len(json.dumps(cells[k], ensure_ascii=False, separators=(",", ":"))) != len(row[k]) for k in cells):
            raise ValueError(f"JSON cells must be compact single-line JSON for {row['case_id']}.")
        if context:
            ctx = context[row["case_id"]]
            expected_metrics = [
                {"ad_variant_id": m["ad_variant_id"], "scope": {"scope_id": m["scope_id"]},
                 "primary": m["primary"], "secondary": m["secondary"]}
                for m in ctx.get("computed_metrics", [])
            ]
            if cells["decision_metrics_json"] != expected_metrics:
                raise ValueError(f"Decision metrics do not match captured metric evidence for {row['case_id']}.")
            scopes = {s["scope_id"]: s for s in ctx.get("scopes", [])}
            limits = {(x.get("ad_id"), x.get("scope_id")): x for x in ctx.get("ad_limits", [])}
            metrics = {(m.get("ad_variant_id"), m.get("scope_id")): m for m in ctx.get("computed_metrics", [])}
            grouped_allocations: Dict[tuple[str, str], float] = {}
            for alloc in allocations:
                ad = alloc.get("ad_variant_id")
                scope = (alloc.get("scope") or {}).get("scope_id")
                if not ad or not scope:
                    raise ValueError(f"Allocation is missing ad_variant_id or scope_id in {row['case_id']}.")
                key = (str(ad), str(scope))
                grouped_allocations[key] = grouped_allocations.get(key, 0.0) + float(alloc["allocation_usd"])
            for (ad, scope), amount in grouped_allocations.items():
                scope_row = scopes.get(scope)
                metric = metrics.get((ad, scope))
                limit = limits.get((ad, scope))
                if not scope_row or scope_row.get("eligible") != 1:
                    raise ValueError(f"Ineligible allocation in {row['case_id']}.")
                if scope_row.get("max_spend_usd") is not None and amount > float(scope_row["max_spend_usd"]) + .011:
                    raise ValueError(f"Scope cap exceeded in {row['case_id']}.")
                if limit and limit.get("max_spend_usd") is not None and amount > float(limit["max_spend_usd"]) + .011:
                    raise ValueError(f"Ad cap exceeded in {row['case_id']}.")
                if not metric or metric.get("primary", {}).get("status") != "confirmed" or metric["primary"].get("value") is None:
                    raise ValueError(f"Allocation lacks confirmed primary evidence in {row['case_id']}.")
                req = ctx.get("request", {})
                if req.get("secondary_metric") and not (
                    metric.get("secondary", {}).get("status") == "confirmed"
                    and metric["secondary"].get("value") is not None
                    and metric["secondary"].get("meets_limit") is True
                ):
                    raise ValueError(f"Allocation lacks verified secondary evidence in {row['case_id']}.")


def _atomic_output(path: Path, rows: List[Dict[str, Any]]) -> None:
    if path.exists():
        raise FileExistsError(f"Refusing to overwrite completed output: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    if temp.exists():
        raise FileExistsError(f"Refusing to overwrite temporary output: {temp}")
    with temp.open("x", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=OUTPUT_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
        f.flush()
        os.fsync(f.fileno())
    temp.rename(path)  # no-clobber rename on the supported Windows runtime


class PartialOutputReplaceError(RuntimeError):
    """The new partial CSV is intact in a temp file and can be installed later."""

    def __init__(self, path: Path, temp_path: Path, attempts: int):
        self.path = path
        self.temp_path = temp_path
        self.attempts = attempts
        super().__init__(
            f"Could not replace partial CSV after {attempts} attempt(s). "
            f"The existing file was preserved; retry after closing file locks. "
            f"Complete temporary output remains at {temp_path}."
        )


PARTIAL_REPLACE_ATTEMPTS = 4
PARTIAL_REPLACE_RETRY_DELAY_SECONDS = 0.05


def _refresh_partial_output(path: Path, rows: List[Dict[str, Any]]) -> None:
    """Atomically refresh a partial CSV, preserving the old file and failed temp."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f"{path.name}.", suffix=".tmp", dir=path.parent)
    temp = Path(temp_name)
    with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=OUTPUT_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
        f.flush()
        os.fsync(f.fileno())
    for attempt in range(PARTIAL_REPLACE_ATTEMPTS):
        try:
            os.replace(temp, path)
            return
        except PermissionError:
            if attempt + 1 == PARTIAL_REPLACE_ATTEMPTS:
                raise PartialOutputReplaceError(path, temp, attempt + 1) from None
            time.sleep(PARTIAL_REPLACE_RETRY_DELAY_SECONDS * (2 ** attempt))
        except OSError:
            raise PartialOutputReplaceError(path, temp, attempt + 1) from None


class FallbackRecoveryFailed(RuntimeError):
    """Recovery did not produce a genuine Gemini text result; prior checkpoint is retained."""


def _is_deterministic_fallback(entry: Dict[str, Any]) -> bool:
    row = entry.get("row", {})
    return str(row.get("rationale", "")).startswith("DETERMINISTIC FALLBACK (Gemini unavailable)")


def _active_checkpoint_entries(entries: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    """Resolve append-only base records plus explicit fallback recovery revisions."""
    active: Dict[str, Dict[str, Any]] = {}
    for entry in entries:
        case_id = str(entry.get("case_id", ""))
        if not case_id:
            raise ValueError("Checkpoint entry is missing case_id.")
        if case_id not in active:
            if entry.get("revision", 1) != 1 or entry.get("recovery_of_revision") is not None:
                raise ValueError(f"Invalid initial checkpoint revision for {case_id}.")
            active[case_id] = entry
            continue
        previous = active[case_id]
        expected_revision = int(previous.get("revision", 1))
        if (entry.get("recovery_of_revision") != expected_revision
                or int(entry.get("revision", 0)) != expected_revision + 1
                or not _is_deterministic_fallback(previous)
                or _is_deterministic_fallback(entry)):
            raise ValueError(f"Duplicate checkpoint for {case_id} lacks a valid explicit fallback recovery revision.")
        active[case_id] = entry
    return active


def _active_rows(active: Dict[str, Dict[str, Any]], case_ids: List[str]) -> List[Dict[str, Any]]:
    return [active[cid]["row"] for cid in case_ids if cid in active]


def _active_contexts(active: Dict[str, Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    return {cid: entry.get("validation_context", {}) for cid, entry in active.items()}


def _fallback_ids(active: Dict[str, Dict[str, Any]], case_ids: List[str]) -> List[str]:
    return [cid for cid in case_ids if cid in active and _is_deterministic_fallback(active[cid])]


def _append_jsonl(path: Path, value: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n")
        f.flush()
        os.fsync(f.fileno())


def _read_case_records(path: Path) -> Dict[str, Dict[str, Any]]:
    records: Dict[str, Dict[str, Any]] = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                record = json.loads(line)
                records[str(record["case_id"])] = record
    return records


def _write_run_status(run_dir: Path, status: str, successful_ids: List[str], expected_ids: List[str],
                      failed: Dict[str, Dict[str, Any]], quarantined: Dict[str, Dict[str, Any]]) -> None:
    if status not in {"INCOMPLETE", "COMPLETE"}:
        raise ValueError("Invalid run status.")
    status_path = run_dir / "run_status.json"
    temp = status_path.with_name(status_path.name + ".tmp")
    classified = set(successful_ids) | set(failed) | set(quarantined)
    skipped_ids = [cid for cid in expected_ids if cid not in classified]
    fallback_ids = [cid for cid, record in failed.items() if record.get("failure_type") == "deterministic_fallback"]
    payload = {"status": status, "completed_count": len(classified),
               "expected_count": len(expected_ids), "completed_case_ids": successful_ids,
               "successful_count": len(successful_ids), "successful_case_ids": successful_ids,
               "failed_count": len(failed), "failed_case_ids": list(failed),
               "skipped_count": len(skipped_ids), "skipped_case_ids": skipped_ids,
               "quarantined_count": len(quarantined), "quarantined_case_ids": list(quarantined),
               "fallback_count": len(fallback_ids), "fallback_case_ids": fallback_ids}
    with temp.open("w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(temp, status_path)


def run_batch(input_path: Path, output_path: Path, run_dir: Path, *, max_api_calls: int,
              dry_run: bool = False, resume: bool = False, expected_count: Optional[int] = 500,
              graph_factory: Optional[Callable[..., Any]] = None, provider_factory: Optional[Callable[..., Any]] = None,
              partial_output_path: Optional[Path] = None, batch_size: Optional[int] = None,
              recovery_case_ids: Optional[Iterable[str]] = None) -> Dict[str, Any]:
    requests = read_requests(input_path, expected_count)
    case_ids = [str(r["case_id"]) for r in requests]
    partial_output_path = partial_output_path or ROOT / "partial_output.csv"
    if dry_run:
        return {"dry_run": True, "cases": len(requests), "api_calls": 0}
    if max_api_calls <= 0:
        raise ValueError("A positive --max-api-calls limit is required.")
    if batch_size is None:
        batch_size = 20
    if batch_size <= 0 or batch_size > 20:
        raise ValueError("batch_size must be between 1 and 20.")
    if output_path.exists():
        raise FileExistsError(f"Refusing to overwrite completed output: {output_path}")
    manifest_path = run_dir / "manifest.json"
    fingerprint = hashlib.sha256(input_path.read_bytes()).hexdigest()
    if run_dir.exists():
        if not resume:
            raise FileExistsError("Run directory already exists; pass --resume to continue it.")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest.get("input_sha256") != fingerprint or manifest.get("case_ids") != case_ids:
            raise ValueError("Resume refused: input data differs from run manifest.")
        saved_cap = manifest.get("max_api_calls")
        if saved_cap is not None and max_api_calls > int(saved_cap):
            raise ValueError("Resume refused: cumulative API-call cap cannot be increased.")
        if saved_cap is None:
            # Older runs did not persist the cap. Adopt the first resumed cap so later
            # batches cannot silently raise it; usage.jsonl still counts all old calls.
            manifest["max_api_calls"] = max_api_calls
            _write_json_replace(manifest_path, manifest)
    else:
        run_dir.mkdir(parents=True)
        manifest = {"input_sha256": fingerprint, "case_ids": case_ids,
                    "llm_model": os.getenv("LLM_MODEL", "gemini-3.5-flash-lite"),
                    "vision_model": os.getenv("VISION_MODEL", "gemini-3.5-flash-lite"),
                    "max_api_calls": max_api_calls}
        _write_json_new(manifest_path, manifest)
    results_path, usage_path = run_dir / "cases.jsonl", run_dir / "usage.jsonl"
    failed_path, quarantine_path = run_dir / "failed_cases.jsonl", run_dir / "quarantined_cases.jsonl"
    results = []
    if results_path.exists():
        results = [json.loads(line) for line in results_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    raw_active = _active_checkpoint_entries(results)
    if not set(raw_active).issubset(case_ids):
        raise ValueError("Checkpoint contains unknown case IDs.")
    failed = _read_case_records(failed_path)
    quarantined = _read_case_records(quarantine_path)
    if not set(failed).issubset(case_ids) or not set(quarantined).issubset(case_ids):
        raise ValueError("Failure or quarantine journal contains unknown case IDs.")
    recover_ids = set(recovery_case_ids or ())
    for cid in recover_ids:
        if cid not in case_ids or cid in quarantined:
            raise ValueError(f"Recovery target {cid} is not an eligible failed case.")
        prior_failure = failed.get(cid, {})
        if (prior_failure.get("failure_type") == "quota_exhausted"
                or prior_failure.get("status_category") == "RESOURCE_EXHAUSTED"):
            raise ValueError(f"Recovery target {cid} exhausted Gemini quota and cannot be retried.")
        if cid in raw_active and not _is_deterministic_fallback(raw_active[cid]):
            raise ValueError(f"Recovery target {cid} already has a non-fallback checkpoint and will not be repeated.")
        if cid not in raw_active and cid not in failed:
            raise ValueError(f"Recovery target {cid} has no prior failed attempt.")

    active: Dict[str, Dict[str, Any]] = {}
    for cid in case_ids:
        entry = raw_active.get(cid)
        if entry is None or cid in quarantined or cid in recover_ids:
            continue
        if _is_deterministic_fallback(entry):
            record = failed.get(cid)
            if record is None:
                record = {"case_id": cid, "failure_type": "deterministic_fallback",
                          "reason": "Legacy checkpoint explicitly marks deterministic Gemini-unavailability fallback.",
                          "trace_path": entry.get("trace_path")}
                _append_jsonl(failed_path, record)
                failed[cid] = record
            continue
        try:
            validate_rows([entry["row"]], [cid], {cid: entry.get("validation_context", {})})
        except (ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
            record = quarantined.get(cid)
            if record is None:
                record = {"case_id": cid, "reason": f"Checkpoint validation failed: {type(exc).__name__}",
                          "checkpoint_revision": entry.get("revision", 1),
                          "trace_path": entry.get("trace_path")}
                _append_jsonl(quarantine_path, record)
                quarantined[cid] = record
            continue
        active[cid] = entry
        failed.pop(cid, None)

    # Recover durable failure intent if the process stopped after the provider
    # journal was flushed but before failed_cases.jsonl was updated.
    for call in UsageJournal.read(usage_path):
        cid = str(call.get("case_id", ""))
        if (call.get("event") == "call_finished" and call.get("success") is False
                and cid in case_ids and cid not in active and cid not in quarantined
                and cid not in failed):
            record = {"case_id": cid, "failure_type": "gemini_api_error",
                      "exception_class": call.get("exception_class"),
                      "http_status_code": call.get("http_status_code"),
                      "status_category": call.get("status_category"),
                      "reason": "Reconciled from the append-only failed-call usage journal."}
            _append_jsonl(failed_path, record)
            failed[cid] = record

    successful = [cid for cid in case_ids if cid in active]
    # Prior failed/quarantined states are terminal unless the user explicitly targets a retry.
    for cid in recover_ids:
        failed.pop(cid, None)
    completed_rows = _active_rows(active, case_ids)
    _refresh_partial_output(partial_output_path, completed_rows)
    _write_run_status(run_dir, "INCOMPLETE", successful, case_ids, failed, quarantined)
    # Fail closed for a trace without a checkpoint: never infer it is safe to repeat a completed call.
    trace_dir = run_dir / "traces"
    if resume:
        _assert_no_uncertain_calls(usage_path)
    if trace_dir.exists():
        for p in trace_dir.glob("*.json"):
            try:
                cid = json.loads(p.read_text(encoding="utf-8"))["case_id"]
            except Exception as exc:
                raise ValueError("Invalid existing trace; resume stopped safely.") from exc
            if cid not in raw_active and cid not in failed and cid not in quarantined:
                raise ValueError("Orphan trace found; refusing to repeat a potentially completed case.")
    for cid, entry in raw_active.items():
        safe_id = re.sub(r"[^A-Za-z0-9_.-]", "_", cid)
        trace_path = run_dir / entry.get("trace_path", f"traces/{safe_id}.json")
        if not trace_path.exists():
            raise ValueError("Historical checkpoint is missing its trace; refusing to alter run history.")
    if len(successful) == len(case_ids) and not failed and not quarantined and not recover_ids:
        rows = _active_rows(active, case_ids)
        contexts = _active_contexts(active)
        validate_rows(rows, case_ids, contexts)
        _atomic_output(output_path, rows)
        _write_json_new(run_dir / "complete.json", {"case_count": len(rows), "output_sha256": hashlib.sha256(output_path.read_bytes()).hexdigest()})
        partial_output_path.unlink(missing_ok=True)
        _write_run_status(run_dir, "COMPLETE", case_ids, case_ids, {}, {})
        calls = UsageJournal(usage_path, max_api_calls).calls
        return {"complete": True, "cases": len(rows), "api_calls": calls,
                "api_calls_remaining": max(0, max_api_calls - calls), "partial_csv_rows": 0}

    pending_ids = [cid for cid in case_ids if
                   (cid not in active and cid not in failed and cid not in quarantined) or cid in recover_ids]
    if not pending_ids:
        calls = UsageJournal(usage_path, max_api_calls).calls
        return {"complete": False, "cases": len(successful), "processed_this_batch": 0,
                "successful_count": len(successful), "failed_count": len(failed),
                "quarantined_count": len(quarantined), "skipped_count": len(case_ids) - len(successful) - len(failed) - len(quarantined),
                "api_calls": calls, "api_calls_remaining": max(0, max_api_calls - calls),
                "partial_csv_rows": len(successful)}

    # Preflight constructs clients only; generation calls happen only in MeteredProvider after journal/budget check.
    factory = provider_factory or get_gemini_provider
    llm = factory(model_env="LLM_MODEL")
    vision = factory(model_env="VISION_MODEL")
    if llm.model != manifest.get("llm_model") or vision.model != manifest.get("vision_model"):
        raise ValueError("Resume refused: configured Gemini model differs from the run manifest.")
    journal = UsageJournal(usage_path, max_api_calls)
    current = {"case_id": "preflight"}
    text_meter = MeteredProvider(llm, journal, lambda: current["case_id"], "text")
    vision_meter = MeteredProvider(vision, journal, lambda: current["case_id"], "vision")
    graph = (graph_factory or build_agent_graph)(llm_caller=lambda prompt, ctx: text_meter.generate_text(prompt), vision_client=vision_meter)
    request_context = {str(r["case_id"]): r for r in requests}
    processed_this_batch = 0
    attempted_this_batch = 0
    quota_stop_case: Optional[str] = None
    for request in requests:
        cid = str(request["case_id"])
        is_recovery = cid in recover_ids
        if (cid in active or cid in failed or cid in quarantined) and not is_recovery:
            continue
        if batch_size is not None and attempted_this_batch >= batch_size:
            break
        previous = raw_active.get(cid) if is_recovery else None
        prior_revision = int(previous.get("revision", 1)) if previous else 0
        prior_call_ids = {int(r["call_id"]) for r in journal.records
                          if r.get("event") == "call_started" and r.get("case_id") == cid and r.get("call_id") is not None}
        current["case_id"] = cid
        try:
            state = graph.invoke(AgentState(case_id=cid, sample=False))
        except APICallBudgetExceeded:
            raise
        except GeminiProviderError as exc:
            quota_exhausted = isinstance(exc, ProviderQuotaExhausted)
            record = {"case_id": cid,
                      "failure_type": "quota_exhausted" if quota_exhausted else "gemini_api_error",
                      "exception_class": exc.exception_class, "http_status_code": exc.http_status_code,
                      "status_category": exc.google_status_category}
            if quota_exhausted:
                record["reason"] = "Gemini quota exhausted; the current batch stopped without further requests."
            failed[cid] = record
            safe_id = re.sub(r"[^A-Za-z0-9_.-]", "_", cid)
            attempts_dir = trace_dir / "failed_cases"
            attempt = len(list(attempts_dir.glob(f"{safe_id}-attempt-*.json"))) + 1 if attempts_dir.exists() else 1
            trace_rel = Path("traces") / "failed_cases" / f"{safe_id}-attempt-{attempt}.json"
            _write_json_new(run_dir / trace_rel, {"case_id": cid, "trace_type": "failed_gemini_attempt",
                                                  "exception_class": exc.exception_class,
                                                  "http_status_code": exc.http_status_code,
                                                  "status_category": exc.google_status_category})
            record["trace_path"] = trace_rel.as_posix()
            _append_jsonl(failed_path, record)
            failed[cid] = record
            attempted_this_batch += 1
            processed_this_batch += 1
            successful = [case_id for case_id in case_ids if case_id in active]
            _refresh_partial_output(partial_output_path, _active_rows(active, case_ids))
            _write_run_status(run_dir, "INCOMPLETE", successful, case_ids, failed, quarantined)
            if quota_exhausted:
                quota_stop_case = cid
                break
            continue
        row = state.get("final_row")
        if not row:
            record = {"case_id": cid, "reason": "Graph produced no formatted result.", "failure_type": "invalid_result"}
            _append_jsonl(quarantine_path, record)
            quarantined[cid] = record
            attempted_this_batch += 1
            processed_this_batch += 1
            _write_run_status(run_dir, "INCOMPLETE", [x for x in case_ids if x in active], case_ids, failed, quarantined)
            continue
        is_fallback = str(row.get("rationale", "")).startswith("DETERMINISTIC FALLBACK (Gemini unavailable)")
        context = {"budget_usd": request.get("budget_usd"), "request": state.get("request", {}),
                   "scopes": state.get("bundle", {}).get("scopes", []),
                   "ad_limits": state.get("bundle", {}).get("ad_limits", []),
                   "computed_metrics": state.get("computed_metrics", []),
                   "bundle": {k: state.get("bundle", {}).get(k, []) for k in
                              ("ads", "deliveries", "outcomes", "secondary_reports", "ab_tests", "video_segments")}}
        safe_id = re.sub(r"[^A-Za-z0-9_.-]", "_", cid)
        revision = prior_revision + 1 if is_recovery and previous else 1
        if is_fallback:
            reason = "Graph returned its explicit deterministic Gemini-unavailability fallback."
            record = {"case_id": cid, "failure_type": "deterministic_fallback", "reason": reason,
                      "raw_row": row, "validation_context": context}
            failed_call = next((r for r in reversed(journal.records)
                                if r.get("event") == "call_finished" and r.get("case_id") == cid
                                and r.get("success") is False), None)
            if failed_call:
                for key in ("exception_class", "http_status_code", "status_category"):
                    if failed_call.get(key) is not None:
                        record[key] = failed_call[key]
            if cid not in failed:
                _append_jsonl(failed_path, record)
            failed[cid] = record
            trace_rel = Path("traces") / "failed_cases" / f"{safe_id}-attempt-{len(list((trace_dir / 'failed_cases').glob(safe_id + '-attempt-*.json'))) + 1}.json"
            failed_trace = {"case_id": cid, "trace_type": "failed_gemini_attempt", "events": state.get("trace_events", []),
                            "usage_records": state.get("usage_records", []), "final_row": row,
                            "exception_class": record.get("exception_class"),
                            "http_status_code": record.get("http_status_code"),
                            "status_category": record.get("status_category")}
            _write_json_new(run_dir / trace_rel, failed_trace)
            record["trace_path"] = trace_rel.as_posix()
            _append_jsonl(failed_path, record)
            failed[cid] = record
            attempted_this_batch += 1
            processed_this_batch += 1
            successful = [case_id for case_id in case_ids if case_id in active]
            _refresh_partial_output(partial_output_path, _active_rows(active, case_ids))
            _write_run_status(run_dir, "INCOMPLETE", successful, case_ids, failed, quarantined)
            continue

        try:
            validate_rows([row], [cid], {cid: context})
        except (ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
            record = {"case_id": cid, "reason": f"Output validation failed: {type(exc).__name__}",
                      "quarantine_type": "invalid_output", "raw_row": row,
                      "validation_context": context}
            attempt_dir = trace_dir / "quarantined"
            attempt_no = len(list(attempt_dir.glob(f"{safe_id}-attempt-*.json"))) + 1 if attempt_dir.exists() else 1
            trace_rel = Path("traces") / "quarantined" / f"{safe_id}-attempt-{attempt_no}.json"
            trace = {"case_id": cid, "trace_type": "quarantined_invalid_output", "events": state.get("trace_events", []),
                     "usage_records": state.get("usage_records", []), "validation_context": context,
                     "final_row": row, "validation_error_class": type(exc).__name__}
            record["trace_path"] = trace_rel.as_posix()
            _append_jsonl(quarantine_path, record)
            quarantined[cid] = record
            _write_json_new(run_dir / trace_rel, trace)
            attempted_this_batch += 1
            processed_this_batch += 1
            _refresh_partial_output(partial_output_path, _active_rows(active, case_ids))
            _write_run_status(run_dir, "INCOMPLETE", [x for x in case_ids if x in active], case_ids, failed, quarantined)
            continue

        if is_recovery:
            new_successful_text = any(
                r.get("event") == "call_finished" and r.get("case_id") == cid
                and r.get("call_type") == "text" and r.get("success") is True
                and int(r.get("call_id", 0)) not in prior_call_ids for r in journal.records)
            if not new_successful_text:
                record = {"case_id": cid, "failure_type": "recovery_without_successful_text",
                          "reason": "Recovery produced no successful Gemini text call."}
                if cid not in failed:
                    _append_jsonl(failed_path, record)
                failed[cid] = record
                attempted_this_batch += 1
                processed_this_batch += 1
                continue
        trace_rel = (Path("traces") / "revisions" / f"{safe_id}-revision-{revision}.json") if is_recovery and previous else (Path("traces") / f"{safe_id}.json")
        trace = {"case_id": cid, "trace_type": "scored_agent_trace", "revision": revision,
                 "recovered_fallback": is_recovery, "events": state.get("trace_events", []),
                 "usage_records": state.get("usage_records", []), "validation_context": context,
                 "final_row": row}
        _write_json_new(run_dir / trace_rel, trace)
        entry = {"case_id": cid, "row": row, "validation_context": context,
                 "revision": revision, "trace_path": trace_rel.as_posix()}
        if is_recovery and previous:
            entry["recovery_of_revision"] = prior_revision
        with results_path.open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(entry, ensure_ascii=False, separators=(",", ":")) + "\n")
            f.flush(); os.fsync(f.fileno())
        results.append(entry)
        raw_active[cid] = entry
        active[cid] = entry
        failed.pop(cid, None)
        quarantined.pop(cid, None)
        attempted_this_batch += 1
        processed_this_batch += 1
        partial_rows = _active_rows(active, case_ids)
        validate_rows(partial_rows, [case_id for case_id in case_ids if case_id in active], _active_contexts(active))
        _refresh_partial_output(partial_output_path, partial_rows)
        _write_run_status(run_dir, "INCOMPLETE", [case_id for case_id in case_ids if case_id in active], case_ids, failed, quarantined)

    successful = [cid for cid in case_ids if cid in active]
    rows = _active_rows(active, case_ids)
    calls = journal.calls
    if len(successful) < len(case_ids) or failed or quarantined:
        validate_rows(rows, successful, _active_contexts(active))
        _refresh_partial_output(partial_output_path, rows)
        _write_run_status(run_dir, "INCOMPLETE", successful, case_ids, failed, quarantined)
        result = {"complete": False, "cases": len(successful), "processed_this_batch": processed_this_batch,
                "successful_count": len(successful), "failed_count": len(failed),
                "quarantined_count": len(quarantined), "skipped_count": len(case_ids) - len(successful) - len(failed) - len(quarantined),
                "api_calls": calls,
                "api_calls_remaining": max(0, max_api_calls - calls), "partial_csv_rows": len(rows)}
        if quota_stop_case:
            result.update({"stop_reason": "quota_exhausted", "stopped_case_id": quota_stop_case})
        return result
    validate_rows(rows, case_ids, _active_contexts(active))
    _atomic_output(output_path, rows)
    _write_json_new(run_dir / "complete.json", {"case_count": len(rows), "output_sha256": hashlib.sha256(output_path.read_bytes()).hexdigest()})
    partial_output_path.unlink(missing_ok=True)
    _write_run_status(run_dir, "COMPLETE", case_ids, case_ids, {}, {})
    return {"complete": True, "cases": len(rows), "processed_this_batch": processed_this_batch,
            "api_calls": calls, "api_calls_remaining": max(0, max_api_calls - calls),
            "partial_csv_rows": 0, "output": str(output_path)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "dataset" / "marketing_requests.csv")
    parser.add_argument("--output", type=Path, default=ROOT / "output.csv")
    parser.add_argument("--run-dir", type=Path, default=CODE_DIR / ".phase5" / "run")
    parser.add_argument("--max-api-calls", type=int, default=int(os.getenv("PHASE5_MAX_API_CALLS", "0")))
    parser.add_argument("--batch-size", type=int, default=20, help="Maximum cases to process sequentially in this invocation (default: 20).")
    parser.add_argument("--recover-case", action="append", default=[], help="Explicitly retry one previously failed case; repeat option for multiple IDs. Quarantined cases cannot be retried.")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    try:
        print(json.dumps(run_batch(args.input, args.output, args.run_dir, max_api_calls=args.max_api_calls,
                                   dry_run=args.dry_run, resume=args.resume, batch_size=args.batch_size,
                                   recovery_case_ids=args.recover_case)))
    except (ValueError, FileExistsError, ProviderQuotaExhausted, APICallBudgetExceeded,
            FallbackRecoveryFailed, PartialOutputReplaceError) as exc:
        print(f"STOPPED: {type(exc).__name__}: {exc}", file=sys.stderr)
        raise SystemExit(2)


if __name__ == "__main__":
    main()
