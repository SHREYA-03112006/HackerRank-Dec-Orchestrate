# Usage report - partial, incomplete run

Prepared: 2026-12-13T17:04:04+05:30

- Run: `code/.phase5/run`.
- Run status: INCOMPLETE; 248 valid predictions out of 500 requests.
- Total API requests started and journaled: 666; finished records: 666.
- Provider/model recorded: `gemini` / `gemini-3.5-flash-lite`.
- Quota stop: final recorded request returned HTTP 429 / `RESOURCE_EXHAUSTED`.
- Cost estimate: unavailable. No reliable applicable pricing/account data was established; no cost was invented.

## Calls

| Request type | Calls | Successful | Failed |
|---|---:|---:|---:|
| Text | 388 | 259 | 129 |
| Vision | 278 | 149 | 129 |
| Total | 666 | 408 | 258 |

- Failed requests recorded as HTTP 429 / `RESOURCE_EXHAUSTED`: 156.

## Token accounting

Unavailable SDK token metadata is not treated as zero. The sums below are reported subtotals only; token consumption for calls without metadata is unknown. Averages divide reported subtotals by all 500 expected requests, as requested, and must not be interpreted as complete token averages.

### All calls

| Token type | Reported subtotal | Calls with count | Calls unavailable | Reported subtotal / 500 expected requests |
|---|---:|---:|---:|---:|
| Input | 1528371 | 408 | 258 | 3056.742 |
| Output | 120841 | 408 | 258 | 241.682 |

### Text

| Token type | Reported subtotal | Calls with count | Calls unavailable | Reported subtotal / 500 expected requests |
|---|---:|---:|---:|---:|
| Input | 1079534 | 259 | 129 | 2159.068 |
| Output | 58546 | 259 | 129 | 117.092 |

### Vision

| Token type | Reported subtotal | Calls with count | Calls unavailable | Reported subtotal / 500 expected requests |
|---|---:|---:|---:|---:|
| Input | 448837 | 149 | 129 | 897.674 |
| Output | 62295 | 149 | 129 | 124.590 |

## Cost

- Estimated total cost: unavailable (no reliable applicable pricing and billing information was established for this run).
- Estimated cost per request: unavailable.
- These entries do not assert that actual cost was zero. Billing settings were not changed during artifact preparation.
- No Gemini/API call was made while preparing this report.
