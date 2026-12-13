# HackerRank Orchestrate: December 2026

## Problem statement

The challenge asks for campaign budget recommendations across 30 marketing campaigns. The solution receives 500 scored requests and must decide which eligible ads and placements to fund, how much to allocate, and how the recommendation follows from evidence available by each request's `as_of` date. See [`problem_statement.md`](problem_statement.md) for the official contract and [`SUBMISSION.md`](SUBMISSION.md) for packaging rules.

## Solution overview

The Python application reads the campaign requests and supplied local evidence, builds a per-request state, and invokes a LangGraph workflow. The workflow retrieves campaign briefs and SQLite records, computes primary and secondary metric evidence conservatively, analyzes usable creative media, evaluates completed comparisons, and formats an allocation decision. A sequential runner validates each result, records usage and traces, and checkpoints progress. An offline evaluator reviews completed outputs without a second model-judging pass.

Unsettled, unavailable, or ambiguous evidence is not silently converted to zero. Missing secondary evidence cannot satisfy a requested limit. The runner does not treat deterministic fallback output as a valid prediction.

## Features

- Maps campaign IDs to briefs using IDs read from brief contents.
- Retrieves campaign, scope, ad, delivery, outcome, secondary metric, A/B, and video-segment evidence from local data.
- Applies `as_of` filtering and preserves conservative metric finality and aggregation behavior.
- Analyzes all usable images in an ad's media gallery with caching; videos are sampled into frames locally using OpenCV.
- Uses Gemini for text reasoning and creative/image analysis, with configurable models and a hard API-call budget.
- Disables SDK retries, does not fall back to OpenAI or another provider, and stops the active batch on quota exhaustion.
- Saves per-case checkpoints and scored traces; partial CSVs contain only valid successful results.
- Validates the published eight-column CSV schema, JSON arrays, budget conservation, evidence gates, and allocation constraints.
- Produces offline evaluation and usage reports with unavailable token or cost data left explicitly unavailable.

## Architecture and workflow

1. `dataset/marketing_requests.csv` supplies the requests and decision dates.
2. `code/tools/retrieval.py` loads brief and database evidence; `code/tools/metrics.py` selects and aggregates reports using explicit evidence and cutoffs.
3. `code/tools/creative_analyzer.py` resolves media, caches image analysis, and extracts video frames locally.
4. `code/agent/graph.py` runs the LangGraph reasoning workflow using the existing agent state and formatter.
5. `code/providers/gemini.py` adapts Google Gemini text and image requests. Provider/model configuration comes from environment variables.
6. `code/main.py` processes cases sequentially, enforces the cumulative call cap, writes usage records, checkpoints and scored traces, and refreshes partial results.
7. `code/evaluation/main.py` performs offline checks after a complete 500-case run. The current partial evaluation report is limited to structural and evidence checks on available rows.

## Technical approach

The implementation is Python-based and keeps retrieval, metrics, agent orchestration, provider calls, validation, and reporting in separate modules. SQLite datasets are read locally. Metric selection applies the request cutoff before report-version selection and relies on explicit reconciliation/replacement and finality evidence; unresolved conflicts remain unavailable with reasons and evidence references. Secondary windows are not pooled when incompatible.

The API client is Gemini-only in the active runtime. `LLM_PROVIDER` and `VISION_PROVIDER` must be `gemini`; model allowlisting, the zero-cost confirmation gate, and the API-call cap are checked before generation. SDK retries are configured for one attempt. The application does not enable billing, use paid grounding, change providers, or automatically switch models. A no-cost outcome still depends on the user's Google AI Studio project remaining Free Tier without linked billing; the application cannot verify account billing state.

## Technology stack

- Python
- LangGraph
- Google's `google-genai` SDK
- SQLite and CSV
- OpenCV for local video frame extraction
- Pillow for image handling
- pytest for offline tests

## Setup and run instructions

From the repository root in Windows PowerShell:

```powershell
python -m venv code/.venv
.\code\.venv\Scripts\Activate.ps1
python -m pip install -r code/requirements.txt
Copy-Item code/.env.example code/.env
```

Edit `code/.env` locally. Set `GEMINI_API_KEY` there; never put it in source, logs, or archives. Keep `GEMINI_ZERO_COST_CONFIRMED=false` unless you have verified that the project is on Free Tier with no billing account or prepaid credits. The example defaults to this safe setting, so model requests will remain gated until you explicitly change it after that verification.

Run the zero-call dry run and offline tests:

```powershell
python code/main.py --dry-run
python -m pytest code/tests --rootdir=code -q
```

A scored run requires a verified zero-cost account configuration, available Gemini quota, and an explicitly chosen cumulative API-call cap. Example for a **new** run only:

```powershell
python code/main.py --run-dir code/.phase5/new-run --max-api-calls 50 --batch-size 20
```

Do not use that command with the current quota-exhausted run. Continue an existing run only with the same run directory and its saved call cap. A full prediction run has not been completed for this repository state.

## Output CSV schema

The official output has exactly these columns in this order:

```text
case_id,allocations_json,unallocated_budget_usd,decision_metrics_json,creative_recommendations_json,comparisons_json,evidence_refs_json,rationale
```

Each `_json` cell is compact JSON containing an array of objects. A complete challenge output requires one row for every one of the 500 scored requests. Do not create rows for failed, quarantined, skipped, or deferred requests.

## Evaluation and testing

The full offline pytest suite was run during this final audit: **86 passed, 1 skipped**. Tests use mocks for provider requests; the optional real connectivity test is excluded from ordinary pytest unless separately and explicitly enabled. No test result proves perfect prediction quality.

The offline evaluator checks schema, coverage, captured evidence dates, output-to-metric consistency, allocation eligibility and caps, budget conservation, evidence references, and traces. It is configured for completed runs. The current [`code/evaluation/evaluation.md`](code/evaluation/evaluation.md) records the partial status and structural checks only; business judgment and allocation optimality still require review.

## Current status and limitations

- **248 valid predictions are available out of 500.**
- **252 predictions are missing:** 188 failed, 11 quarantined, and 53 skipped/deferred.
- The run stopped after Gemini returned HTTP 429 `RESOURCE_EXHAUSTED` (quota exhausted).
- **`output.csv` is partial and is not a complete 500-case result.** It contains only the 248 validated available rows; no placeholders were added.
- The last confirmed offline test report is 86 passed, 1 skipped. Check [`SUBMISSION_STATUS.md`](SUBMISSION_STATUS.md) and the evaluation reports for details.
- Full challenge evaluation, a complete 500-row output, and final submission validation remain outstanding.
- The run-level directory does not contain `partial_output.csv`; the validated partial was found at the repository root.

## Submission artifacts

The current local artifacts are:

- [`output.csv`](output.csv): partial 248-row output, explicitly not a complete submission.
- [`code.zip`](code.zip): source, dependencies, reports, partial results, and available scored traces.
- [`agent-trace.zip`](agent-trace.zip): available sanitized coding-session trace export and trace instructions.
- [`chat_transcript.zip`](chat_transcript.zip): `log.txt` and `agent-trace.zip` at the archive root.
- [`SUBMISSION_STATUS.md`](SUBMISSION_STATUS.md): current incompleteness and missing-case counts.

The available coding-session trace was captured before the current session was closed; its final raw rollout may not yet be present. The archives have been integrity-checked, but the challenge's complete-output requirement remains unmet. Do not describe these artifacts as a complete submission.

## Future improvements

1. Resolve the quota limitation without enabling billing or switching to a paid service.
2. Review failed and quarantined case records before any explicitly authorized recovery or new run.
3. Complete all 500 requests while preserving the cumulative call cap and existing evidence.
4. Run the full offline evaluator against the completed output, review non-automatable judgments, then regenerate and verify submission artifacts.
