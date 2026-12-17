# Known Issues and Limitations

- Starlette HTTPX TestClient emits a non-blocking deprecation warning.
- Favicon requests return HTTP 404; favicon support is not implemented.
- Connection-pool cleanup lacks dedicated instrumentation testing; pytest fixtures dispose engines.
- Not every combination of supporting-repository writes has dedicated atomicity coverage. Treat this as optional test debt.
- Credential redaction only covers limited key/value and `sk-` patterns. Comprehensive privacy guardrails belong to Step 13; do not treat this as full privacy compliance.
- SQLite serializes concurrent writes and may contend under load.
- Database action idempotency uniqueness prevents duplicate rows, not duplicate external side effects or exactly-once delivery.

- Step 04 concurrency uses conditional status updates; a dedicated simultaneous-writer race test remains optional coverage debt.

- Capture contracts simulate channel formats; production provider authentication/signature checks are absent.
- Capture database failure is covered by HTTP 503 injection; no Step 08 database changes were made.
- One Starlette HTTPX TestClient deprecation warning remains.

- Phone normalization strips formatting but does not validate numbering plans or infer a country code.
- UUID5 candidate lead IDs are stable per captured event and are not cross-channel identity resolution.
- One non-blocking Starlette HTTPX TestClient deprecation warning remains.

- Step 07 identity uniqueness recovery is implemented and covered by controlled failure injection; SQLite is not a reliable environment for writer stress guarantees.

- Step 07 uniqueness recovery is verified with deterministic two-session failure injection, not simultaneous-writer stress; SQLite writer serialization limits concurrency simulation.
- Broader capture-endpoint cross-channel phone and Instagram sender test matrix remains optional verification debt.

- Gemini live API behavior has not been verified. Mocked provider error coverage and outbound schema compatibility tests pass; live behavior may vary by model/API release.
- One Starlette HTTPX TestClient deprecation warning remains.

Step 08 verification: 79 tests pass; Ruff passes. The remaining Starlette/HTTPX TestClient deprecation warning is non-blocking. A live Gemini request was not sent because no LLM_API_KEY is configured and no paid call was authorized.

Step 09 limitations: clarification templates are English-only; safety phrase matching is narrow and is not comprehensive Step 13 guardrail/privacy protection. Clarification expiration is an explicit method with no scheduler. A crash after committing QUALIFICATION_IN_PROGRESS can leave the event requiring manual recovery. SQLite concurrent-writer guarantees are not claimed.

Step 09 verification: 111 passed, 0 failed; Ruff passed. One pre-existing Starlette/HTTPX TestClient deprecation warning remains.

Step 10 limitations: scoring vocabulary and confidence are deterministic heuristics, not calibrated or independently evaluated; Steps 14–15 own evaluation. The supported-services catalogue is not defined, so need relevance uses a small action vocabulary and category text. HOT eligibility depends on evidence fields for near-term intent. Qualification stale-snapshot checking is transaction-local and does not claim cross-process optimistic locking on SQLite. Low confidence is stored in score signals/activity for later routing; Step 11 must honor it. `qualification_v2` remains reserved for Step 15, while `qualification_v1` remains default.
Step 10 verification: 139 passed, 0 failed, 1 existing Starlette/HTTPX TestClient deprecation warning; Ruff passed.
