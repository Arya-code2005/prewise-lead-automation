# Prewise Lead Automation

## Overview
A local, auditable AI-powered lead automation project for Prewise Digital.

## Business problem
Lead information from social and website sources needs a consistent process for qualification and follow-up while preventing duplicate work and routing sensitive cases to people.

## Proposed workflow
Capture → Qualify → Store → Score → Act. The LLM will extract structured details; deterministic Python rules will own scoring and state transitions.

## Technology stack
Python, FastAPI, Pydantic, SQLAlchemy, SQLite, provider-independent LLM adapters, pytest, Ruff, and scikit-learn.

## Installation
Use Python 3.11 or 3.12, then run:

```powershell
python -m pip install -e ".[dev]"
Copy-Item .env.example .env
```

## Start FastAPI

```powershell
python -m uvicorn app.main:app --reload
```

The root route is `/`; health check is `/health`.

## Tests

```powershell
python -m pytest -v
python -m ruff check .
```

## Current implementation status
Step 01 implementation is in place. The user reports local verification with Python 3.12.10, dependencies installed, three passing tests, Ruff passing, successful FastAPI startup, and HTTP 200 from `/` and `/health`. The reported run had one non-blocking Starlette deprecation warning. Later workflow features remain pending.

## Project documentation
- [Agent instructions](AGENTS.md)
- [Master plan](docs/master_plan.md)
- [Project status](docs/project_status.md)
- [Agent handoff](docs/agent_handoff.md)
- [Decisions](docs/decisions.md)
- [Known issues](docs/known_issues.md)
- [Requirements traceability](docs/requirements_traceability.md)
- [Environment setup](docs/environment_setup.md)
