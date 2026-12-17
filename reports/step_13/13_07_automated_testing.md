# 13.7 Automated safety and privacy testing

- **Implementation status:** Verified; retrospective report.
- **Files changed:** New `tests/unit/test_redaction.py`, new `tests/integration/test_guardrails_privacy.py`; existing identity, qualification, action, automation and template tests extended; Gemini body test extended.
- **Functionality:** Synthetic attack patterns, form fields, strict schema, redaction, audit traceability, opt-out and review persistence, template screening and additive migration are covered. Tests use FakeLLMClient, simulated adapters, and isolated SQLite.
- **Verification:** `.venv\Scripts\python.exe -m pytest -v`: 207 passed, 0 failed, 1 warning. Ruff passed.
- **Bugs and fixes:** Fixed template-screening regex syntax and protected audit correlation IDs from phone-number masking.
- **Assumptions:** Existing regression tests count toward acceptance where they directly verify the behavior.
- **Limitations:** No live provider calls, external messages/bookings, or formal penetration test.
- **Contract changes:** None.
- **Blockers:** None for automated verification.
