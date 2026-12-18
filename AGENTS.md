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
Follow `docs/master_plan.md` in order. The user authorized continuation from Step 15C through Step 18 on 18 December 2026. Preserve completed work and frozen evaluation inputs. Complete offline deliverables if live evaluation remains blocked, with partial evaluation disclosed. Do not commit, push, publish, submit, enable paid services, or perform real external messaging or booking.

## Current verification provenance
The user reports local verification on Python 3.12.10: dependencies installed, pytest 3 passed/0 failed/1 warning (0.98 seconds), Ruff passed, FastAPI startup succeeded, and GET `/` and `/health` returned HTTP 200. Keep these labeled user-provided unless independently rerun and recorded.

Latest continuation verification on Python 3.12.16 passed 259 tests in each of two environments, with zero failures and one existing Starlette/HTTPX warning. Ruff, dataset validation, real local API startup/capture, clean-source demo, guided setup and booking checks passed. Current live evidence remains partial at 27/80 with 52/150 attempts used. The latest handoff and final report supersede historical counts.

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

For the authorized continuation, use `reports/step_15/`, `reports/step_16/`, `reports/step_17/`, and `reports/step_18/`. Keep historical reports and results. Record current evidence separately. Commands and project paths must work when returned to `E:\Lead_Automation`. Use paths relative to the repository root. Preserve the transferred `.venv`; `.venv-local` is an ignored verification environment for this laptop.

## Future sessions
Read the latest handoff before coding, continue from current tracked state, and do not unnecessarily rewrite completed functionality. Rewriting completed work requires a documented reason. Implement only the currently authorized roadmap step.
