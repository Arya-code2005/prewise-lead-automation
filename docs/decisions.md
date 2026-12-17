# Architecture Decisions

- Python target remains >=3.11, preferring 3.12; do not change it to accommodate local 3.15 beta.
- LLM extracts information; deterministic Python code owns scoring and business rules.
- External integrations use replaceable adapters; local operation should need no paid services.
- Use FastAPI, Pydantic, SQLAlchemy, and SQLite as specified.
- Use Pydantic v2 for transport-independent validated domain contracts and JSON Schema generation.
- Keep unknown extracted information null; defaults may represent absence but never infer facts.
- Keep LLM extraction separate from deterministic scoring, routing, state changes, and safety decisions.
- Keep persistence models separate from domain models to prevent storage concerns leaking into contracts.
- Use Python Protocol interfaces for repository, LLM, messaging, and calendar boundaries so implementations remain replaceable.
- Freeze downstream contracts before implementation; a later change needs documented justification and regression tests.
- Step 02 assumption: external interfaces are synchronous for the initial local workflow; async support requires a future documented contract decision.
