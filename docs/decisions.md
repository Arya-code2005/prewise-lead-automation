# Architecture Decisions

- Python target >=3.11, prefer 3.12.
- LLM extraction is separate from deterministic scoring and business rules.
- Pydantic domain contracts remain independent from persistence.
- SQLAlchemy 2.x ORM records are separate from Pydantic domain models.
- Repository operations flush but do not commit; caller owns atomic transaction boundaries. `session_scope` commits on success, rolls back on error, closes session.
- SQLite is the local default; `create_all` initialization is idempotent but is not a migration system.
- Qualification is stored as JSON-mode data and rehydrated through Pydantic JSON validation; score fields/signals/rubric are stored separately.
- Narrow audit/error credential redaction is a persistence safeguard, not complete privacy protection.
- Unique outbound action rows do not provide exactly-once external delivery.
- SQLite is selected for local use; concurrent writes serialize.

- State changes use a status-conditional SQL update and activity insertion in the caller transaction; duplicate same-status requests are no-ops.
- CLOSED permits only OPTED_OUT to preserve a later opt-out request; CLOSED and HANDED_OVER are excluded from automation.

- Step 05 stores validated inbound payload fields as JSON on webhook events through an additive migration; previous records receive an empty JSON object.
- Capture routes use simulated source contracts; authentication/signature validation is deferred until a production integration is authorized.

- Step 06 uses a fixed UUID5 namespace and source plus internal event ID for a stable candidate lead ID; it is not a deduplication key across events/channels.
- Unprefixed phone numbers are retained as digits without assuming a default country.

- Identity conflicts are retained as captured webhook events with an explicit human-review marker, rather than merging or mutating either CRM lead.

- Gemini uses the existing `generateContent` REST adapter with `x-goog-api-key`; credentials remain in headers and are never included in returned errors. A real provider failure does not switch to fake output.
- Gemini response schema is derived from Qualification and sent in `generationConfig.responseJsonSchema`; the older `responseSchema` field is deprecated in the API reference. Local refs are inlined, optional unions encoded as nullable type arrays, and Decimal budget represented as a string to avoid JSON floating-point precision loss. Pydantic remains the authoritative validator.
- Provider failures use bounded service retry/repair; authentication errors are terminal. Live provider verification requires a separately authorized API call.
