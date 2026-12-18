# 15.2 Evaluation Runner

- **Status:** Implemented.
- **Implementation:** Runner resumes incrementally, interleaves variants by case for paired coverage, records workflow revision hashes and per-variant attempted/completed/incomplete/unattempted counts, and shares the persistent ledger among result directories under `evaluation/results/`. Cross-revision resume is rejected.
- **Files changed:** `evaluation/runner.py`; `tests/unit/test_evaluation_runner.py`; original and corrected `evaluation/results/` artifacts.
- **Verification:** Offline fake-client tests cover leakage prevention, isolation, balanced resume order, revision mismatch rejection, shared ledger, and budget enforcement. Original live run remains 22/150 attempts including smoke.
- **Bugs/risks:** The original partial run is pre-fix and cannot be resumed into corrected workflow results.
- **Blockers:** Provider quota/rate limit.
- **Next action:** Resume the same run and ledger after quota availability.
