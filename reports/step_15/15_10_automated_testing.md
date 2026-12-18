# 15.10 Automated Testing

- **Status:** Passed offline regression.
- **Implementation:** Added fake-client tests for hash validation, ground-truth isolation, prompt selection, isolated state, metrics, request ledger, incremental persistence, resume and report generation.
- **Files changed:** `tests/unit/test_evaluation_runner.py`; `tests/integration/test_guardrails_privacy.py`; evaluation modules.
- **Verification:** Full `pytest -v`: 240 passed, 0 failed, 1 existing Starlette/HTTPX TestClient deprecation warning. Ruff: all checks passed. Tests use fake/no-call clients and isolated DBs; live calls were separate smoke/pilot/evaluation commands.
- **Bugs/risks:** No test simulates live Gemini quota behavior end-to-end; saved rate-limit diagnostics remain incomplete.
- **Blockers:** None for offline testing; live evaluation remains quota-blocked.
- **Next action:** Keep ordinary pytest offline and rerun regression after any resumed-run code changes.
