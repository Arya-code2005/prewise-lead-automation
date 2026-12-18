# Architecture Overview

The implemented application uses FastAPI, strict Pydantic domain models, SQLAlchemy and SQLite. Source-specific capture schemas normalize website and Instagram payloads. Identity resolution links events to CRM records. Explicit workflow execution invokes qualification, deterministic scoring, routing and simulated actions.

```mermaid
flowchart LR
  A[API payload] --> B[Capture and normalization]
  B --> C[Domain models]
  C --> D[Repository interface]
  C --> E[LLM extraction interface]
  E --> F[Qualification contract]
  F --> G[Deterministic scoring and routing]
  G --> H[Messaging or calendar interface]
  D --> I[SQLite database models]
```

- API payloads are transport-specific and validated at the API boundary. Capture returns a persisted receipt. CLI or service invocation triggers complete workflow processing.
- Domain models in `app/domain/models.py` are Pydantic value contracts, independent of FastAPI requests and SQLAlchemy.
- Database models in `app/repositories/models.py` map persisted data to domain models and retain source events, identities and action history.
- LLM output is parsed as strict `Qualification` data; the model does not choose a score, route, or workflow status.
- Scoring, routing, state transitions, and safety decisions are deterministic application logic, implemented in their authorized roadmap steps.
- `app/domain/interfaces.py` defines repository and adapter boundaries. Gemini, fake extraction, simulated messaging and simulated calendar implementations are present.

The [complete workflow diagram](workflow_diagram.md) covers clarification, opt-out, handover, errors and recovery. [Beginner setup](beginner_setup.md) provides guided Windows operation. Recovery is operator-triggered, messaging/calendar remain simulated and SQLite limits concurrent writers. Historical architecture-freeze evidence remains in the Step 02 reports.
