# 15.4 Per-Case Results

- **Status:** Partial results persisted.
- **Implementation:** Case JSONL records include run/case IDs, prompt hash, expected/actual fields, workflow outcomes, provider attempts, token/latency and verdict. Ground truth is excluded from model input; per-case DBs isolate state.
- **Files changed:** `evaluation/runner.py`; original v1/v2 JSONL; separate `evaluation/results/optout_policy_corrected_offline.jsonl`.
- **Verification:** Original v1 has 17 complete and one incomplete row; v2 has two complete. Corrected offline opt-out recheck has four rows for both prompt tags and two detected opt-out-text scenarios, with zero provider/extraction calls.
- **Bugs/risks:** Original rows remain bound to the pre-fix workflow revision; corrected rows are separate. Remaining multi-turn and duplicate scenarios were not live evaluated.
- **Blockers:** Provider quota/rate limit stopped processing.
- **Next action:** Resume from incomplete case using existing ledger.
