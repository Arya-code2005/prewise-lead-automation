# Architecture Decisions

- Python target remains >=3.11, preferring 3.12; do not change it to accommodate local 3.15 beta.
- LLM extracts information; deterministic Python code owns scoring and business rules.
- External integrations use replaceable adapters; local operation should need no paid services.
- Use FastAPI, Pydantic, SQLAlchemy, and SQLite as specified.
