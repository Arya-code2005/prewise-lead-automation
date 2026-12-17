# Database Schema

SQLAlchemy 2.x models live in `app/repositories/models.py`; domain models remain separate. `initialize_database(engine)` uses `Base.metadata.create_all` and is idempotent; it preserves existing tables and rows. `build_engine` uses `DATABASE_URL`, defaulting to `sqlite:///./data/leads.db`, creates the parent directory, and turns on SQLite foreign keys.

## Tables and relationships

```mermaid
erDiagram
  LEADS ||--o{ LEAD_IDENTITIES : has
  LEADS ||--o{ ACTIVITY_HISTORY : records
  LEADS ||--o{ WEBHOOK_EVENTS : receives
  LEADS ||--o{ OUTBOUND_ACTIONS : triggers
  LEADS ||--o{ ERROR_QUEUE : references
  WEBHOOK_EVENTS ||--o{ ERROR_QUEUE : relates
  LEADS ||--o{ AUDIT_LOGS : records
```

| Table | Main columns and constraints | Indexes / storage notes |
|---|---|---|
| `leads` | UUID string PK; source/event; optional contact; message; qualification/evidence JSON; nullable classification, numeric score, reason, confidence; status/owner/opt-out; created/updated/received timestamps. CHECK score 0..10 and confidence 0..1. | status, created_at, owner indexes. New records default to NEW and remain unscored. |
| `lead_identities` | UUID string PK; FK lead with cascade delete; type, namespace, normalized value, created timestamp. Unique (type, namespace, value). | Lookup index on type/value. |
| `webhook_events` | UUID string PK; source, nullable external event ID, optional lead FK, status, received/processed times, error detail. | Unique (source, external ID); SQLite permits multiple NULL IDs. |
| `activity_history` | UUID string PK; required lead FK cascade, type, description; optional actor; JSON metadata; timestamp. | Lead/created index. Repository appends via `record_activity`; no workflow transition logic. |
| `outbound_actions` | Caller UUID PK; lead FK; type/status; required unique idempotency key; optional message/ref/error; attempt count and timestamps. | status/created index. Uniqueness prevents duplicate rows, not exactly-once external delivery. |
| `error_queue` | UUID string PK; optional lead and webhook FKs; operation, code, description; attempts, retry time/status, timestamps. | failure status/retry eligibility index. Descriptions receive narrow credential pattern redaction. |
| `audit_logs` | UUID string PK; optional lead FK/correlation; operation; masked input and sanitized output JSON; decision/action; nullable model/prompt/latency/token fields; timestamp. | Lead/created index. Values receive narrow credential pattern redaction; no full privacy guarantee. |

All tables use declared foreign keys; SQLite connections enable enforcement with `PRAGMA foreign_keys=ON`. JSON columns use SQLAlchemy JSON serialization. Qualification is stored as Pydantic JSON-mode data and hydrated using `Qualification.model_validate_json`, preserving Decimal and enum decoding. Score fields/signals/rubric are stored separately and reconstructed as `ScoreResult`. SQLite does not preserve timezone offset metadata in `DateTime`; lead retrieval restores UTC for naive stored timestamps.

## Repository operations and transactions

`SqlAlchemyLeadRepository`: `create`, `get_by_id`, `update`, `find_by_contact`, `save_qualification`, `get_qualification`, `save_score`, `get_score`, `record_activity`, `get_activity_history`. Supporting repositories provide identity add/find; webhook add/get; outbound action add/get by idempotency key; error queue add/get; audit add. All repository methods flush and do not commit. Caller owns transaction. `session_scope(factory)` begins a transaction, commits on normal exit, rolls back on exceptions, and always closes the session. Tests must dispose their engine before deleting temporary DB directories.

## Operational limitations

SQLite supports local development and modest workloads; concurrent writes serialize and may contend. Uniqueness is a database guard, not an external delivery guarantee. PostgreSQL migration should use a migration tool such as Alembic, review UUID and JSONB mapping, timestamp/timezone semantics, constraints and indexes, and test concurrency behavior. Current schema initialization is `create_all`, not a versioned migration system.
