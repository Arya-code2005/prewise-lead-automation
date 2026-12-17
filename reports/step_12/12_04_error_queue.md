# 12.4 Error queue

- **Status:** Implemented; retrospective verification.
- **Files:** `app/repositories/models.py`, `database.py`, `supporting.py`, recovery tests and CLI.
- **Implementation:** Stores operation references, sanitized failure category/description, attempt budget, eligibility, status and minimal metadata. Repeated open failures for a referenced operation update the existing record.
- **Verification:** Error persistence, deduplication, resolution, exhaustion and migration are covered by the 190-pass full suite.
- **Bugs/fixes:** Action reference and recovery metadata were added additively; error records update instead of multiplying on repeated failures.
- **Assumptions:** Referenced operation identifiers determine whether an open error is a duplicate.
- **Limitations:** Sanitization is intentionally limited pending Step 13; DB outage cannot persist a queue item.
- **Contract changes:** Additive ORM columns; domain contracts unchanged.
- **Blockers:** None.
