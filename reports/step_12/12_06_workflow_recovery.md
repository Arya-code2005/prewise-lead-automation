# 12.6 Interrupted workflow recovery

- **Status:** Implemented; retrospective verification.
- **Files:** `app/services/qualification_workflow.py`, `app/services/action_orchestration.py`, repository migration and workflow tests.
- **Implementation:** Supports due deferred qualification retry and explicit stale-event recovery; stale actions are escalated; booking confirmation recovers independently of booking.
- **Verification:** Stale recovery state/opt-out checks, long Retry-After deferral, BOOKED confirmation retry, and post-booking opt-out passed in the 190-test full suite.
- **Bugs/fixes:** Preserved booking state and prevented confirmation retry from creating a second booking.
- **Assumptions:** Default stale qualification threshold is 900 seconds.
- **Limitations:** Process crash after an unpersisted adapter effect cannot be reconciled; uncertain actions require review. SQLite does not promise multi-process guarantees.
- **Contract changes:** Additive `processing_started_at` recovery column; no domain contract changes.
- **Blockers:** None.
