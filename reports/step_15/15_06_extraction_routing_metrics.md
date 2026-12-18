# 15.6 Extraction and Routing Metrics

- **Status:** Partial metrics generated.
- **Implementation:** Added normalized per-field extraction, critical-field, missing-field, unsupported-evidence, structured-output, route, review, clarification, opt-out and unsafe-action metrics.
- **Files changed:** `evaluation/metrics.py`; `evaluation/results/*_metrics.json`.
- **Verification:** Structured output succeeded for 17/17 v1 extraction cases and 2/2 v2 cases. Routing accuracy: v1 11/18; v2 1/2. Unsafe actions: 0/18 v1 and 0/2 v2. Human-review recall unavailable because no expected review-positive case occurred in these partial samples. Full results include per-field denominators.
- **Bugs/risks:** Need/service/timeline/location exact comparisons require blinded semantic review. Original live WARM-07 recorded the production precheck miss and evaluator quarantine. The detector was subsequently fixed and both frozen opt-out-text cases were re-run offline across v1/v2; zero extraction and zero simulated actions were observed.
- **Blockers:** Incomplete live coverage after quota/rate limit; offline opt-out rechecks are not live model scores.
- **Next action:** Resume corrected evaluation after quota is available and manually review semantic mismatches; do not adjust prompts against frozen labels.
