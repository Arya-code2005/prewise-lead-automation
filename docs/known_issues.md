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
- Database failure HTTP 503 behavior is implemented but lacks a dedicated endpoint failure injection test.
- One Starlette HTTPX TestClient deprecation warning remains.

- Phone normalization strips formatting but does not validate numbering plans or infer a country code.
- UUID5 candidate lead IDs are stable per captured event and are not cross-channel identity resolution.
- One non-blocking Starlette HTTPX TestClient deprecation warning remains.

- Step 07 identity uniqueness `IntegrityError` recovery/re-resolution under concurrent requests is not yet implemented or tested. SQLite serializes writes, but this does not replace conflict recovery.

- Step 07 uniqueness recovery is verified with deterministic two-session failure injection, not simultaneous-writer stress; SQLite writer serialization limits concurrency simulation.
- Broader capture-endpoint cross-channel phone and Instagram sender test matrix remains optional verification debt.
