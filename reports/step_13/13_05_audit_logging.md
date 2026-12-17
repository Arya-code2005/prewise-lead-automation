# 13.5 Audit logging

- **Implementation status:** Implemented; retrospective report.
- **Files changed:** `app/repositories/models.py`, `database.py`, `supporting.py`; qualification, scoring, routing, action, safety and identity workflows.
- **Functionality:** Existing `audit_logs` gains additive `metadata_json`; records correlate event/lead/action across validated qualification, safety decisions, identity conflict, qualification decision, score/rubric/confidence, route, action outcome, attempt and opt-out cancellation. Sanitization is applied in the existing repository.
- **Verification:** End-to-end qualification-score-route-action trace, masked inquiry values, prompt/model metadata, action outcome, and old-schema migration preservation passed in the 207-test suite.
- **Bugs and fixes:** Internal numeric UUID fragments were initially mistaken for phone numbers; correlation UUIDs are now preserved while customer IDs remain masked.
- **Assumptions:** Existing caller-owned transaction boundaries own audit writes.
- **Limitations:** Local SQLite audit is not tamper-evident or remotely retained.
- **Contract changes:** Additive audit `metadata_json` column; no domain contract change.
- **Blockers:** None identified.
