# 12.7 Recovery entry point

- **Status:** Implemented; retrospective verification.
- **Files:** `scripts/recover.py`, `tests/integration/test_recovery_cli.py`, `docs/reliability_and_recovery.md`.
- **Implementation:** CLI lists/inspects unresolved failures, retries due operations, processes bounded batches with dry run, recovers stale qualification, escalates aged pending actions, and creates synthetic retry demos.
- **Verification:** Synthetic CLI exhaustion demonstration passed; full suite 190 passed.
- **Bugs/fixes:** Demo-only zero-delay policy avoids making operational retry commands bypass due times.
- **Assumptions:** Operator invokes recovery; no scheduler/worker is required.
- **Limitations:** CLI uses local configured database/provider for qualification retry; only synthetic action demo is guaranteed offline.
- **Contract changes:** None.
- **Blockers:** None.
