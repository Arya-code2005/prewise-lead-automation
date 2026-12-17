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

- Gemini live API was subsequently verified by the user with `gemini-3.5-flash-lite`, prompt v1, 1,860.62 ms, 212 input/301 output/513 total tokens, and a valid Qualification. This records a single user-run smoke result; model/API behavior can still vary.
- One Starlette HTTPX TestClient deprecation warning remains.

Historical Step 08 verification: the local suite and Ruff passed at that checkpoint; live Gemini was then unverified. The user later reported a successful smoke test (model `gemini-3.5-flash-lite`, prompt v1, 1,860.62 ms, 212 input/301 output/513 total tokens, valid Qualification).

Step 09 limitations: clarification templates are English-only; safety phrase matching is narrow and is not comprehensive Step 13 guardrail/privacy protection. Clarification expiration is an explicit method with no scheduler. A crash after committing QUALIFICATION_IN_PROGRESS can leave the event requiring manual recovery. SQLite concurrent-writer guarantees are not claimed.

Step 09 verification: 111 passed, 0 failed; Ruff passed. One pre-existing Starlette/HTTPX TestClient deprecation warning remains.

Step 10 limitations: scoring vocabulary and confidence are deterministic heuristics, not calibrated or independently evaluated; Steps 14–15 own evaluation. The supported-services catalogue is not defined, so need relevance uses a small action vocabulary and category text. HOT eligibility depends on evidence fields for near-term intent. Qualification stale-snapshot checking is transaction-local and does not claim cross-process optimistic locking on SQLite. Step 11 enforces the low-confidence review threshold. `qualification_v2` remains reserved for Step 15, while `qualification_v1` remains default.

Step 11 limitations: all messaging/calendar effects are simulations; fixed slots are not real availability. The three-message cap is an engineering assumption pending business approval. A crash after adapter execution and before DB acknowledgement can leave an action pending; retry/reconciliation is Step 12. SQLite serializes writers and does not provide production concurrency guarantees. Credential/privacy protection remains limited until Step 13.
Step 11 verification: 177 passed, 0 failed, 1 existing Starlette/HTTPX TestClient deprecation warning; Ruff passed. The warning originates from Starlette's TestClient importing HTTPX and is unrelated to routing/action behavior.

Step 12 limitations: Recovery is operator-triggered through `scripts/recover.py`; there is no background scheduler. Simulated adapters do not guarantee production idempotency. A crash after simulated side effect but before database acknowledgement can leave an unknown PENDING result, which is escalated rather than blindly replayed. SQLite writer contention constrains concurrent recovery guarantees. A database outage cannot be written to the unavailable error queue. Error/credential redaction remains limited pending Step 13. Retry defaults (three attempts, 1-second initial, 30-second maximum) and the three-message cap are engineering assumptions pending business approval. Existing Starlette/HTTPX TestClient deprecation warning remains.

Step 12 verification: 190 passed, 0 failed, 1 existing warning; Ruff passed. No live Gemini, production messaging, or calendar calls were made.
Step 10 verification: 139 passed, 0 failed, 1 existing Starlette/HTTPX TestClient deprecation warning; Ruff passed.

Step 13 limitations: prompt-injection and unsafe-personalization screening are heuristic and cannot guarantee complete protection; recursive PII/credential masking is pattern-based and is not complete anonymization. Local SQLite audit logs are not tamper-evident or remotely retained. Messaging/calendar remain simulated. The system does not provide regulatory compliance, a staffed human-review console, production provider authentication, or exactly-once external delivery. No live Gemini call was made after moving its prompt into `systemInstruction`; request-body behavior is mocked in tests. One existing Starlette/HTTPX TestClient deprecation warning remains.

Step 13 verification: 207 passed, 0 failed, 1 existing warning; Ruff passed. `.env`, `.venv`, and local `*.db` files are ignored by Git. No live provider call, real message, or real booking occurred.

Step 14 evaluation limitations: the 40-case dataset is synthetic and too small to estimate real-world prevalence or conversion. Labels are rubric-based human annotations, not observed business outcomes. DUP-02/03 identity observations are evaluation-only workflow fixtures because Instagram raw capture does not accept email or phone. Prompt v2 preserves clarification context but is less explicit than v1 about some output fields, including `missing_critical_fields` and `consultation_requested`; it was not tuned against this dataset. No evaluation metrics, live Gemini requests, or verified cost estimates were produced in Step 14.
