# 11.8 — Documentation

**Status:** Implemented. **Files:** `docs/routing_and_actions.md`, Step 11 reports and project tracking documents.

Documented route matrix/safety precedence, templates, cap assumption, local adapters, explicit selection, action persistence/idempotency, workflow CLI, provider options, and failure/SQLite/crash limitations. Includes runnable Windows/Linux fake commands and a separate explicit booking-selection command.

**Verification:** Commands and behavior were checked against the implemented CLI/service; offline fake HOT CLI run succeeded. Ruff passed. **Bugs/fixes:** Corrected stale Gemini live-verification statements in tracking docs. **Assumptions:** Demo commands use synthetic sample data. **Limitations:** Gemini invocation is user-run and may incur provider cost; no live call made. **Contract changes:** BOOKED documented. **Blockers:** None. **Next:** Step 12 reliability work.
