# Submission status - PARTIAL / INCOMPLETE

Prepared: 2026-12-13T17:04:04+05:30

- **Predictions available:** 248 / 500.
- **Artifact status:** PARTIAL. The full 500-case run is INCOMPLETE.
- **Missing predictions:** 252 (188 failed, 11 quarantined, 53 skipped/deferred).
- **Stop reason:** Gemini returned HTTP 429 / `RESOURCE_EXHAUSTED` (quota exhausted). The latest journal entry is the quota failure; no additional request was made during artifact preparation.
- **Output file:** `output.csv` contains a byte-for-byte copy of the validated 248-row partial results. It has no fabricated rows and is not a complete 500-case result.
- **Offline tests:** 86 passed, 1 skipped (full offline pytest suite run during this final audit).

This does **not** satisfy the challenge's complete 500-request output requirement. Failed, quarantined, skipped, and deterministic-fallback cases are not counted as predictions. The 32 deterministic-fallback cases are included within the 188 failed cases and excluded from `output.csv`.
