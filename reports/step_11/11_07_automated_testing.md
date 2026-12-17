# 11.7 — Automated testing

**Status:** Complete. **Files:** `tests/unit/test_routing.py`, `tests/unit/test_message_templates.py`, `tests/unit/test_simulated_messaging.py`, `tests/unit/test_simulated_calendar.py`, `tests/integration/test_automation_workflow.py`, updated state-machine tests.

Coverage includes route matrix and 0.65 threshold; safety precedence; template safety; simulated adapter success/failure/idempotency; clarification and warm replay; HOT invitation, explicit slot booking, duplicate prevention, confirmation failure, COLD park, sensitive review, opt-out before adapter, message cap, and failed delivery status preservation.

**Verification:** Full suite: **177 passed, 0 failed**, one existing Starlette/HTTPX deprecation warning; Ruff passed. Targeted Step 11 integration tests passed. Tests use FakeLLMClient and temporary SQLite databases; no live provider or outbound service calls. **Fixes:** Coverage exposed and fixed naive SQLite timestamp rehydration. **Limitations:** No production external adapter or concurrency/stress guarantee. **Contract changes:** BOOKED enum transition covered. **Blockers:** None. **Next:** Keep tests isolated as future steps extend workflow.
