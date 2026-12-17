# 11.5 — Action orchestration

**Status:** Implemented. **Files:** `app/services/action_orchestration.py`, `app/repositories/action_ledger.py`, action integration tests.

Routing decisions, durable action reservations/results, activities, message cap (default 3), opt-out/status rechecks, human handoff, explicit booking selection, booking persistence, and confirmation outcomes are connected. Database transactions close before adapters run; action/idempotency records survive process restarts through the existing table.

**Verification:** Replay, message cap, failed delivery/status, opt-out race recheck, booking failure, and no-duplicate booking scenarios passed. **Fixes:** SQLite timestamp hydration and relevant uniqueness races corrected. **Assumptions:** Failed messages count against cap; cap is not a confirmed business policy. **Risks/limitations:** External execution to database acknowledgement crash window; SQLite write contention. **Contract change:** Additive BOOKED status. **Blockers:** None. **Next:** Step 12 bounded retries and recovery.
