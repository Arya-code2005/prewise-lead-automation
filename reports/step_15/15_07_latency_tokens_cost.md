# 15.7 Latency, Tokens, and Cost

- **Status:** Partial measurements persisted.
- **Implementation:** Recorded provider-reported token usage, attempt latency and separate end-to-end scenario latency; missing metadata remains null.
- **Files changed:** `evaluation/metrics.py`; `evaluation/results/*_metrics.json`.
- **Verification:** v1: 19 attempts, 17 successful, 2 failed; provider mean 2,285.245 ms, p95 3,534.261 ms; 3,998 input and 5,237 output tokens. v2: 2 successful attempts; mean 3,039.923 ms, p95 3,073.868 ms; 639 input and 966 output tokens. Smoke adds one successful call outside variant metrics.
- **Bugs/risks:** Partial samples are not comparable. No verified effective-date pricing source was recorded, so cost is unavailable, not zero.
- **Blockers:** Quota/rate limit stopped full run.
- **Next action:** Resume evaluation; use official dated pricing before estimating cost.
