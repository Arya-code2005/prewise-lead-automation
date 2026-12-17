# 11.4 — Simulated consultation calendar

**Status:** Complete. **Files:** `app/adapters/calendar/simulated.py`, `app/services/action_orchestration.py`, booking/workflow tests.

Four fixed UTC sample slots are offered as demo-only availability. A selected slot must have been offered and is reserved in the existing action ledger. A success persists a synthetic Teams reference, activity, and SCORED-to-BOOKED transition. Booking and confirmation results remain distinct; booking replay returns the existing booking.

**Verification:** Adapter idempotency/failure/double-booking tests and integration tests for explicit selection, unavailable/unoffered slot, duplicate request, and confirmation failure passed; Ruff passed. **Fixes:** Slot reservation uniqueness uses a savepoint and resolves a persisted conflict. **Assumptions:** SQLite database is the shared source for restart-safe slot reservations. **Limitations:** Adapter's in-memory lock is process-local; static availability is not real. **Contract change:** Added BOOKED status and transitions. **Blockers:** None. **Next:** Step 12 reliability work.
