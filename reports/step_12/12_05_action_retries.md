# 12.5 Outbound action retries

- **Status:** Implemented; retrospective verification.
- **Files:** `app/services/action_orchestration.py`, action ledger, action recovery and workflow tests.
- **Implementation:** Retries reuse the action ID/idempotency key, check current status/opt-out/eligibility/cap/budget, resolve successes, and escalate uncertain `PENDING` outcomes.
- **Verification:** Failed send retry, exhaustion, repeat prevention, opt-out, message cap, booking confirmation and duplicate booking scenarios passed; full suite 190 passed.
- **Bugs/fixes:** Retry errors deduplicate; retry counts include failed attempts; event association parses only the actual message key format.
- **Assumptions:** Failed sends count toward the existing three-message cap.
- **Limitations:** Simulated adapters only; external exactly-once delivery is not guaranteed.
- **Contract changes:** No domain contract changes.
- **Blockers:** None.
