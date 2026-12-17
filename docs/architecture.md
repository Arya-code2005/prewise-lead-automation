# Architecture Overview

The system separates external payloads, validated domain contracts, persistence, extraction, and deterministic decisions.

```mermaid
flowchart LR
  A[API payload] --> B[Capture and normalization]
  B --> C[Domain models]
  C --> D[Repository interface]
  C --> E[LLM extraction interface]
  E --> F[Qualification contract]
  F --> G[Deterministic scoring and routing]
  G --> H[Messaging or calendar interface]
  D -. future implementation .-> I[Database models]
```

- API payloads are transport-specific and will be validated at the API boundary.
- Domain models in `app/domain/models.py` are Pydantic value contracts, independent of FastAPI requests and SQLAlchemy.
- Database models belong in a persistence module in a later step and must map to, not replace, domain models.
- LLM output is parsed as strict `Qualification` data; the model does not choose a score, route, or workflow status.
- Scoring, routing, state transitions, and safety decisions are deterministic application logic, implemented in their authorized roadmap steps.
- `app/domain/interfaces.py` defines repository and external adapter boundaries; concrete adapters are later work.

No state-transition behavior, database access, scoring algorithm, or production integration is implemented by this architecture step.
