# Known Issues and Limitations

- Starlette HTTPX TestClient emits a non-blocking deprecation warning.
- Favicon requests return HTTP 404; favicon support is not implemented.
- Connection-pool cleanup lacks dedicated instrumentation testing; pytest fixtures dispose engines.
- Not every combination of supporting-repository writes has dedicated atomicity coverage. Treat this as optional test debt.
- Credential redaction only covers limited key/value and `sk-` patterns. Comprehensive privacy guardrails belong to Step 13; do not treat this as full privacy compliance.
- SQLite serializes concurrent writes and may contend under load.
- Database action idempotency uniqueness prevents duplicate rows, not duplicate external side effects or exactly-once delivery.

- Step 04 concurrency uses conditional status updates; a dedicated simultaneous-writer race test remains optional coverage debt.
