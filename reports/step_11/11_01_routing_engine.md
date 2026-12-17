# 11.1 — Deterministic routing engine

**Status:** Complete. **Files:** `app/services/routing.py`, `app/domain/enums.py`, `app/domain/state_machine.py`, `docs/contracts.md`, `docs/state_machine.md`, routing/state-machine tests.

HOT maps to consultation, WARM to follow-up, and COLD to PARK. Opt-out, closed/booked states, identity conflicts, handoff, extraction failures, sensitive/injection flags, low confidence (including 0.65), and pending clarification take precedence. Reasons are recorded with routing activity; no LLM selects the route.

**Verification:** Routing and workflow regression checks passed as part of 177-test suite; Ruff passed. **Fixes:** Added BOOKED state for the missing successful-booking workflow state. **Assumptions/risks:** Cold nurture is disabled by default; synthetic routing inputs are validated persisted CRM facts. **Limitations:** English product policy and supported-service rules are not defined. **Blockers:** None. **Next:** Step 12 reliability work.
