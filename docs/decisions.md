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
