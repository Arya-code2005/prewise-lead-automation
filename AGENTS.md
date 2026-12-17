# Agent Instructions

## Objective
Build Prewise Lead Automation: capture, qualify, store, score, and act on synthetic leads through an auditable AI-assisted workflow.

## Architecture principles
- LLMs extract information; deterministic Python code scores leads.
- Enforce business rules and state transitions in code.
- Keep external integrations replaceable.
- Run locally without paid infrastructure.
- Use synthetic customer data only; never hardcode credentials.
- Avoid unnecessary frameworks and overengineering.

## Technology stack
Python 3.11/3.12 target, FastAPI, Pydantic v2, SQLAlchemy, SQLite, provider-independent LLM adapter, pytest, Ruff, scikit-learn, Mermaid, Git/GitHub.

## Sequential implementation rules and task boundary
Follow `docs/master_plan.md` in order. Current authorized scope is STEP 01 only until explicitly instructed otherwise. Do not begin later steps automatically.

## Current verification provenance
The user reports local verification on Python 3.12.10: dependencies installed, pytest 3 passed/0 failed/1 warning (0.98 seconds), Ruff passed, FastAPI startup succeeded, and GET `/` and `/health` returned HTTP 200. Keep these labeled user-provided unless independently rerun and recorded.

## Session startup and continuity
Before coding, read this file, `docs/project_status.md`, and the latest `docs/agent_handoff.md`; inspect the repository and Git state. Repository documentation, Git history, and handoff files are the source of project context, not chat history.

## Testing and reporting
Write appropriate tests for implemented features. Run relevant tests and lint checks when specified. Report exact commands and actual outcomes; never claim unrun checks passed. After each subtask update its report, handoff, and progress tracker. Record blockers, bugs, and remaining work.

## Git conventions
Use meaningful conventional commits (for example, `chore: initialize lead automation project and tracking system`). Preserve existing user changes. Do not create or publish a public remote repository without approval.

## Secret handling
Never commit `.env`, API keys, passwords, tokens, or real customer data. Use synthetic data and safe placeholders.

## Mandatory reporting
Create a report under `reports/step_01/` for each Step 01 subtask. Keep status, tests, blockers, bugs, risks, decisions, assumptions, contract changes, commit, and next action accurate. Update `docs/agent_handoff.md` after every subtask.

## Future sessions
Read the latest handoff before coding, continue from current tracked state, and do not unnecessarily rewrite completed functionality. Rewriting completed work requires a documented reason. Implement only the currently authorized roadmap step.
