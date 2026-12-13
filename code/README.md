# HackerRank Orchestrate December 2026 — Solution

## Setup

### 1. Python Environment
```bash
cd code
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Gemini Free Tier Configuration
Copy `.env.example` to `code/.env`, set `GEMINI_API_KEY` from Google AI Studio, and leave both providers set to `gemini`. The default model is `gemini-3.5-flash-lite`; `gemini-3.1-flash-lite` is also allowlisted. Model names can be selected with `LLM_MODEL` and `VISION_MODEL`.

Before setting `GEMINI_ZERO_COST_CONFIRMED=true`, confirm in Google AI Studio that the project has Free Tier access and **no linked billing account or prepaid credits**. This check cannot be performed locally without making an API call. The provider refuses to create a client unless this value is true. Keep `.env` private; never paste the key into source files, logs, or chat.

The application makes no grounding/tool requests, retries no quota errors, and never switches models or providers. If quota is exhausted, it raises a clear error and stops the AI request. This strict no-billing guarantee also depends on keeping billing unlinked in AI Studio; the application cannot inspect or unlink account billing.

### 3. Data Sources
The solution reads directly (in read-only mode) from the 8 SQLite databases, CSV files, campaign briefs (`dataset/campaign_briefs/`), and media assets (`dataset/media/`) under `dataset/`.

### 4. Run Tests
```bash
python -m pytest code/tests --rootdir=code -v
```

Ordinary tests use mocks and make no network requests. An optional one-request connectivity test is skipped unless both explicit gates are supplied after user approval:

```powershell
$env:RUN_GEMINI_CONNECTIVITY = "1"
$env:GEMINI_CONNECTIVITY_APPROVED = "YES"
python -m pytest code/tests/test_gemini_provider.py -k connectivity -v
```

No connectivity test is run as part of normal pytest.

## Phase 5 reproduction (explicitly opt in)

The batch runner is sequential, processes at most 20 cases per invocation, and defaults to a no-write, zero-call dry run. It refuses to overwrite `output.csv` or a prior run directory. Keep the run directory as the checkpoint and scored trace archive; resume only with the same input file and model configuration.

```powershell
# Offline validation only; zero provider construction and zero API calls
python code/main.py --dry-run

# A scored run requires a deliberately chosen hard cap for *all* text and Vision requests.
# This command is provided for later use; it was not run during development.
python code/main.py --run-dir code/.phase5/run --max-api-calls 2000

# Resume from the same run folder after an interruption
python code/main.py --run-dir code/.phase5/run --max-api-calls 2000 --resume

# Windows PowerShell: process the next sequential batch of at most 20 cases
python code/main.py --run-dir code/.phase5/run --max-api-calls 2000 --resume --batch-size 20

# A previously failed case is retried only when explicitly selected; quarantined cases are not retryable
python code/main.py --run-dir code/.phase5/run --max-api-calls 2000 --resume --recover-case CASE_ID --batch-size 1

# After and only after all 500 cases completed and root output.csv was validated:
python code/evaluation/main.py --run-dir code/.phase5/run
```

The `--max-api-calls` limit is mandatory in practice; `PHASE5_MAX_API_CALLS` can provide it instead. The limit counts each text or image generation request before sending it, so an interrupted/failed request still consumes a slot. Gemini remains the only provider, the configured model allowlist is enforced, the SDK is configured for one attempt, and there is no paid fallback, billing activation, model switching, or grounding. Preflight validates the existing provider/key/zero-cost gate without sending a generation request. A dry run reads and validates all 500 IDs and writes no files.

Non-quota Gemini API failures are recorded in `failed_cases.jsonl` and the runner continues. A `RESOURCE_EXHAUSTED` quota failure is recorded and stops the current batch; later cases are not sent in that invocation. A deterministic fallback is a failed case, never a successful prediction. Invalid outputs and invalid historical checkpoints are recorded in `quarantined_cases.jsonl`; their original result/trace is retained and they are skipped on resume. Neither category is retried automatically. Only an explicit `--recover-case CASE_ID` can retry a failed case, and quarantined cases cannot be retried. Reuse the same `--run-dir` and exactly the same numeric `--max-api-calls` value across PowerShell batches; the cap is saved in the run manifest and cannot be increased on resume. For older manifests without a saved cap, the first resumed invocation adopts and persists its supplied cap. The status file reports successful, failed, skipped (not yet attempted), and quarantined counts separately.

Intermediate cases and API usage journal live in the run directory, separate from final `output.csv`. Each valid genuine case is checkpointed and gets a JSON scored-agent trace without prompts, request payloads, headers, or credentials. While a run is incomplete, root `partial_output.csv` contains only validated successful predictions, never fallback, failed, skipped, or quarantined rows; it is refreshed after every successful checkpoint. Resume checks the input fingerprint, unique IDs, existing traces, and cumulative journal call cap. The official `output.csv` is created only after all 500 unique cases have valid successful predictions and final checks pass; otherwise status remains `INCOMPLETE`. Both CSV formats use the published eight columns, compact JSON cells, UTF-8, and LF record endings. An existing official output is never overwritten.

The evaluator is offline. It writes one automated verdict per case plus `evaluation/usage_report.md` after a complete run. It checks coverage, evidence cutoff where captured dates exist, metric/output consistency, eligibility, primary and secondary allocation gates, caps, and budget conservation. Business optimality, correctness of evidence interpretation, and creative judgments still require human review. Missing SDK token metadata stays unavailable; actual zero is retained. Cost estimates remain unavailable unless applicable pricing and billing information can be established reliably. The zero-cost confirmation gate depends on the user's external verification that the project is Free Tier and has no billing or prepaid credits; the tool cannot verify that account state.

Scored agent traces under the run directory are distinct from Codex coding-session rollout traces described in the repository's `agent_trace_instructions.md`. The runner does not collect or rewrite coding-session traces.

## Current run status

The latest local run has 248 valid predictions out of 500. It stopped after Gemini returned HTTP 429 `RESOURCE_EXHAUSTED`; 252 predictions remain missing (188 failed, 11 quarantined, 53 skipped/deferred). Root `output.csv` is a copy of the 248-row partial output and is not a complete challenge result. The latest offline pytest result is 86 passed and 1 skipped. See the repository-root `SUBMISSION_STATUS.md` and `code/evaluation/partial_results_report.md`.
