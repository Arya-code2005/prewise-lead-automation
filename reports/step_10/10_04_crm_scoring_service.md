# 10.4 — CRM scoring service

**Status:** Implemented. **Verification:** CRM integration cases pass; full suite 139 passed, 0 failed; Ruff passed.

`LeadScoringService` loads persisted qualifications and uses the existing repository and `LeadTransitionService`. Complete qualifications can score; incomplete ones require exhaustion/no-response activity, and leads still awaiting clarification are rejected. Score, `SCORED` transition, and activity share `session_scope`; qualification SHA-256 snapshots reject stale work and suppress duplicate score activities while allowing a changed qualification to be rescored.

**Files:** `app/services/lead_scoring.py`, `tests/integration/test_lead_scoring.py`. **Risks/assumptions:** Readiness uses existing Step09 activity markers; stale snapshot checks do not claim cross-process optimistic locking on SQLite. **Bugs/blockers:** None found. **Next:** Step 11 may consume the persisted human-review signal when authorized.
