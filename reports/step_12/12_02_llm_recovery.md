# 12.2 LLM recovery

- **Status:** Implemented; retrospective verification.
- **Files:** `app/adapters/llm/clients.py`, `app/adapters/llm/errors.py`, `app/services/qualification_extraction.py`, qualification tests.
- **Implementation:** Reused bounded retry/repair, terminal authentication and unsupported-model handling, sanitized metadata, and explicit failure without fake-provider fallback.
- **Verification:** Mocked provider and extraction tests are included in the 190-pass full suite; no live call was made.
- **Bugs/fixes:** Retry classification preserves provider status/category without exposing provider response payloads.
- **Assumptions:** Existing `qualification_v1` remains default; Pydantic remains authoritative.
- **Limitations:** Live provider behavior can vary; long Retry-After requires explicit recovery.
- **Contract changes:** No domain contract change.
- **Blockers:** None.
