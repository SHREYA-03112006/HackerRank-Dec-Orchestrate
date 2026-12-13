"""Offline Phase 5 evaluator and usage reporter; never invokes a model."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional

CODE_DIR = Path(__file__).resolve().parents[1]
ROOT = CODE_DIR.parent
sys.path.insert(0, str(CODE_DIR))

from main import UsageJournal, read_requests  # noqa: E402
from agent.output_formatter import OUTPUT_COLUMNS  # noqa: E402
from main import validate_rows  # noqa: E402

PRE_RUN_MARKER = "PRE-RUN STATUS: no completed 500-case run has been evaluated."


def _available_source_ids(context: Dict[str, Any]) -> set[str]:
    """Collect IDs and media paths present in the captured per-case evidence bundle."""
    available: set[str] = set()
    request = context.get("request", {})
    campaign_id = request.get("campaign_id")
    if campaign_id:
        available.add(f"campaign_brief:{campaign_id}")
    records: List[Dict[str, Any]] = []
    records.extend(context.get("scopes", []))
    records.extend(context.get("ad_limits", []))
    bundle = context.get("bundle", {})
    for name in ("ads", "deliveries", "outcomes", "secondary_reports", "ab_tests", "video_segments"):
        records.extend(bundle.get(name, []))
    for record in records:
        if not isinstance(record, dict):
            continue
        for key, value in record.items():
            if key.endswith("_id") and value is not None:
                available.add(str(value))
            if key == "media_path" and value:
                available.update(part.strip() for part in str(value).splitlines() if part.strip())
    return available


def _unverified_evidence_refs(row: Dict[str, Any], context: Dict[str, Any]) -> List[str]:
    available = _available_source_ids(context)
    refs = json.loads(row["evidence_refs_json"])
    return sorted({str(ref["source_id"]) for ref in refs
                   if ref.get("source_id") and str(ref["source_id"]) not in available})


def _read_checkpoint(run_dir: Path) -> List[Dict[str, Any]]:
    path = run_dir / "cases.jsonl"
    if not path.exists():
        raise ValueError("Completed run checkpoint is missing.")
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def evaluate_run(run_dir: Path, input_path: Path, output_path: Path, *, report_dir: Optional[Path] = None,
                 overwrite: bool = False) -> Dict[str, Any]:
    complete_path = run_dir / "complete.json"
    if not complete_path.exists() or not output_path.exists():
        raise ValueError("Offline reports are generated only after a completed run and final CSV exist.")
    marker = json.loads(complete_path.read_text(encoding="utf-8"))
    if hashlib.sha256(output_path.read_bytes()).hexdigest() != marker.get("output_sha256"):
        raise ValueError("Final CSV hash does not match completed run marker.")
    requests = read_requests(input_path, expected_count=500)
    ids = [str(x["case_id"]) for x in requests]
    with output_path.open(encoding="utf-8-sig", newline="") as f:
        import csv
        reader = csv.DictReader(f)
        if reader.fieldnames != OUTPUT_COLUMNS:
            raise ValueError("Final CSV schema is not the required eight-column schema.")
        rows = list(reader)
    entries = _read_checkpoint(run_dir)
    by_case = {x["case_id"]: x for x in entries}
    if len(by_case) != len(entries) or set(by_case) != set(ids):
        raise ValueError("Checkpoint coverage or uniqueness does not match the 500 inputs.")
    contexts = {cid: by_case[cid].get("validation_context", {}) for cid in ids}
    validate_rows(rows, ids, contexts)

    verdicts = []
    for row in rows:
        cid = row["case_id"]
        item = by_case[cid]
        safe_id = "".join(c if c.isalnum() or c in "_.-" else "_" for c in cid)
        trace = run_dir / "traces" / f"{safe_id}.json"
        trace_ok = trace.exists()
        trace_doc = json.loads(trace.read_text(encoding="utf-8")) if trace_ok else {}
        context = item.get("validation_context", {})
        as_of = str(context.get("request", {}).get("as_of", ""))
        temporal_violations = []
        bundle = context.get("bundle", {})
        for group in ("deliveries", "outcomes", "secondary_reports", "ab_tests", "video_segments"):
            for evidence in bundle.get(group, []):
                d = evidence.get("delivery_date") if group == "deliveries" else evidence.get("reported_on")
                if d is not None and as_of and str(d) > as_of:
                    temporal_violations.append(group)
        allocation_checks = "passed" if not temporal_violations else "failed: evidence after as_of"
        unverified_refs = _unverified_evidence_refs(row, context)
        verdicts.append((cid, trace_ok, allocation_checks, temporal_violations,
                         len(json.loads(row["evidence_refs_json"])), json.loads(row["allocations_json"]), unverified_refs))

    lines = ["# Offline evaluation", "", "Automated checks are mechanical consistency checks, not an independent proof of optimality or perfect correctness.", "",
             "## Per-case verdicts", "", "| case_id | verdict | reasoned verdict and automated checks | evidence refs | allocation records |", "|---|---|---|---:|---:|"]
    for cid, trace_ok, check, _, ref_count, allocations, unverified_refs in verdicts:
        checks = "PASS" if trace_ok and check == "passed" and not unverified_refs else "REVIEW"
        row = next(r for r in rows if r["case_id"] == cid)
        rationale = " ".join(str(row.get("rationale", "")).split()).replace("|", "\\|")
        ref_note = f"; unverified evidence source IDs: {', '.join(unverified_refs)}" if unverified_refs else "; evidence source IDs found in captured records"
        reason = f"Automated checks {checks.lower()}; {len(allocations)} allocation(s), ${float(row['unallocated_budget_usd']):.2f} left unallocated{ref_note}. Agent rationale: {rationale} Human review is still needed for evidence interpretation and business judgment."
        lines.append(f"| {cid} | {checks} | trace={'present' if trace_ok else 'missing'}, {check}. {reason} | {ref_count} | {len(allocations)} |")
    lines += ["", "## Automated checks", "", "- Input coverage and unique case IDs: checked against all 500 requests.",
              "- CSV schema, JSON cells, budget conservation, scope eligibility/caps, confirmed primary evidence, and requested secondary limits: checked.",
              "- Trace presence, captured evidence publication dates relative to `as_of`, and evidence reference IDs against captured source records: checked where records are available; unmatched references are marked REVIEW.",
              "", "## Human review required", "", "Automated checks cannot reliably establish whether evidence interpretation is substantively correct, whether the selected primary goal is the best business choice, whether creative judgments are sound, or whether the allocation is optimal among alternatives. Review the cited evidence and rationale. This report does not claim perfect correctness."]
    eval_text = "\n".join(lines) + "\n"

    journal = UsageJournal.read(run_dir / "usage.jsonl")
    starts = [x for x in journal if x.get("event") == "call_started"]
    finishes = [x for x in journal if x.get("event") == "call_finished"]
    counts = Counter((x.get("call_type"), x.get("provider"), x.get("model")) for x in starts)
    finish_by_id = {x.get("call_id"): x for x in finishes if x.get("call_id") is not None}
    token_totals = {"input_tokens": [], "output_tokens": []}
    for start in starts:
        f = finish_by_id.get(start.get("call_id"), {})
        for key in token_totals:
            token_totals[key].append(f.get(key))
    all_calls_finished = len(finishes) == len(starts) and len(finish_by_id) == len(finishes)
    summary_tokens = {k: (sum(v) if all_calls_finished and v and all(x is not None for x in v) else None) for k, v in token_totals.items()}
    usage_lines = ["# Usage report", "", f"- Total API calls started (includes interrupted requests): {len(starts)}",
                   f"- Completed request records: {len(finishes)}", f"- Text calls: {sum(n for (kind, _, _), n in counts.items() if kind == 'text')}",
                   f"- Vision calls: {sum(n for (kind, _, _), n in counts.items() if kind == 'vision')}", "", "## Provider and model counts", ""]
    for (kind, provider, model), n in sorted(counts.items()):
        usage_lines.append(f"- {kind}: {provider}/{model}: {n} calls")
    usage_lines += ["", "## Per-model token totals", ""]
    model_names = sorted({str(x.get("model")) for x in starts if x.get("model")})
    for model_name in model_names:
        model_starts = [x for x in starts if x.get("model") == model_name]
        model_finishes = [finish_by_id.get(x.get("call_id"), {}) for x in model_starts]
        usage_lines.append(f"- {model_name}: {len(model_starts)} calls")
        for key, label in (("input_tokens", "input"), ("output_tokens", "output")):
            values = [x.get(key) for x in model_finishes]
            total = sum(values) if values and all(v is not None for v in values) and len(model_finishes) == len(model_starts) else "unavailable"
            average = total / len(ids) if isinstance(total, (int, float)) else "unavailable"
            usage_lines.append(f"  - {label} tokens: {total}; average per all {len(ids)} requests: {average}")
    usage_lines += ["", "## Token accounting", "", f"- Input tokens: {summary_tokens['input_tokens'] if summary_tokens['input_tokens'] is not None else 'unavailable (SDK omitted metadata for at least one request)'}",
                    f"- Output tokens: {summary_tokens['output_tokens'] if summary_tokens['output_tokens'] is not None else 'unavailable (SDK omitted metadata for at least one request)'}"]
    for key, label in (("input_tokens", "Input"), ("output_tokens", "Output")):
        known = [x for x in token_totals[key] if x is not None]
        usage_lines.append(f"- {label} tokens across requests with reported counts: {sum(known) if known else 'none'}; requests with unavailable count: {sum(x is None for x in token_totals[key])}")
        average = summary_tokens[key] / len(ids) if summary_tokens[key] is not None else "unavailable"
        usage_lines.append(f"- Average {label.lower()} tokens per request across all {len(ids)} requests: {average}")
    usage_lines += ["", "### By call type", ""]
    for call_type in ("text", "vision"):
        typed_starts = [x for x in starts if x.get("call_type") == call_type]
        typed = [finish_by_id.get(x.get("call_id"), {}) for x in typed_starts]
        usage_lines.append(f"- {call_type.title()}: {len(typed_starts)} calls started; {sum(bool(x) for x in typed)} finished")
        for key, label in (("input_tokens", "input"), ("output_tokens", "output")):
            values = [x.get(key) for x in typed]
            known = [x for x in values if x is not None]
            val = sum(known) if known else "none reported"
            usage_lines.append(f"  - {label} tokens: {val}; unavailable requests: {sum(x is None for x in values)}")
    usage_lines += ["", "## Cost estimate", "", "- Estimated total cost: unavailable (model pricing and account billing state have not been independently established).",
                    "- Estimated cost per request: unavailable (total estimated cost is unavailable).",
                    "- No cost or token amount is inferred when authoritative pricing or SDK token metadata is missing.", ""]

    dest = report_dir or CODE_DIR / "evaluation"
    dest.mkdir(parents=True, exist_ok=True)
    eval_path, usage_path = dest / "evaluation.md", dest / "usage_report.md"
    existing_content = [p.read_text(encoding="utf-8") for p in (eval_path, usage_path) if p.exists() and p.stat().st_size]
    replaceable_placeholders = bool(existing_content) and all(PRE_RUN_MARKER in value for value in existing_content)
    if not overwrite and existing_content and not replaceable_placeholders:
        raise FileExistsError("Evaluation reports already exist; pass --overwrite to replace completed reports.")
    eval_path.write_text(eval_text, encoding="utf-8", newline="\n")
    usage_path.write_text("\n".join(usage_lines), encoding="utf-8", newline="\n")
    return {"cases": len(verdicts), "calls": len(starts), "evaluation": str(eval_path), "usage_report": str(usage_path)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--input", type=Path, default=ROOT / "dataset" / "marketing_requests.csv")
    parser.add_argument("--output", type=Path, default=ROOT / "output.csv")
    parser.add_argument("--report-dir", type=Path, default=CODE_DIR / "evaluation")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    print(json.dumps(evaluate_run(args.run_dir, args.input, args.output, report_dir=args.report_dir, overwrite=args.overwrite)))


if __name__ == "__main__":
    main()
