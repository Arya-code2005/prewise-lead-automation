# Prewise Digital Lead Automation

A local, auditable prototype for capturing website and Instagram-style service inquiries, qualifying them with structured AI extraction, scoring them deterministically, and routing them to simulated follow-up or human review. It is built for the Prewise Digital AI Engineer assignment and uses synthetic customer data.

> **Quick start:** Use Python 3.11 or 3.12. On Windows, open PowerShell in the repository folder and run `powershell -NoProfile -ExecutionPolicy Bypass -File .\Setup.ps1`, then `powershell -NoProfile -ExecutionPolicy Bypass -File .\Start.ps1`. This runs the offline demo with `FakeLLMClient`; it does not need a Gemini key and sends no real messages or calendar invitations. To open the browser UI, run `powershell -NoProfile -ExecutionPolicy Bypass -File .\Start.ps1 -Mode Api -Port 8001` and visit [http://127.0.0.1:8001/demo](http://127.0.0.1:8001/demo). Stop the server with Ctrl+C.

## Problem and proposed solution

Small service teams receive inquiries in different channels, manually gather missing details, copy records into a CRM, decide which inquiries need attention, and follow up. This can delay responses, lose context, or create duplicate work. This prototype provides a shared capture-to-action workflow with persisted evidence, transparent scoring, safe opt-out handling, bounded recovery, and operator review.

The language model extracts facts into a validated `Qualification` structure. Deterministic Python applies safety policies, calculates scores, transitions statuses, and chooses routes. The workflow is explicitly invoked after capture; accepting a webhook does not automatically qualify a lead or send an action.

## Key capabilities

- FastAPI endpoints validate website and Instagram-style webhook payloads.
- Normalization and identity resolution reuse exact normalized email/phone and channel-scoped sender identities; conflicting identities are sent for review.
- SQLAlchemy and SQLite persist leads, qualifications, scores, identities, source events, activity, actions, audit metadata, and recoverable errors.
- A provider-independent LLM interface supports offline `FakeLLMClient` and an opt-in Gemini adapter with structured output validation, bounded retry, and repair.
- Python computes evidence-backed HOT/WARM/COLD scores, confidence, state transitions, safety checks, and permitted actions.
- The browser demo provides synthetic capture, processing, CRM, audit, recovery, error queue, evaluation views, and explicit simulated slot selection.
- Idempotency keys, message caps, opt-out checks, retry limits, and operator recovery protect action execution.

## System architecture and workflow

```mermaid
flowchart LR
    S[Website or Instagram-style inquiry] --> C[FastAPI capture and validation]
    C --> N[Normalize and persist event]
    N --> I[Resolve identity and deduplicate]
    I --> CRM[(SQLite CRM, identities, event history)]
    I --> T[Explicit workflow invocation]
    T --> G{Opt-out / safety / replay checks}
    G -->|Opt-out| O[Suppress automated outreach]
    G -->|Sensitive or conflict| H[Human review]
    G -->|Allowed| L[Structured AI extraction]
    L --> V[Validate Qualification]
    V --> Q{Missing facts?}
    Q -->|Yes| CL[Clarification, bounded rounds]
    Q -->|No or exhausted| D[Deterministic score and route]
    D -->|HOT| B[Invitation, explicit slot, simulated booking]
    D -->|WARM| W[Approved simulated follow-up]
    D -->|COLD| P[Park / nurture]
    D -->|Low confidence| H
    B --> A[Idempotent action and activity history]
    W --> A
    P --> A
    L -. provider failure .-> E[Error queue and bounded recovery]
    A -. uncertain failure .-> E
    CRM -.-> AUD[Masked audit records]
    E -->|Operator retry or review| H
```

The [workflow diagram](docs/workflow_diagram.md) has the detailed paths and implementation notes. Capture and persistence are real local application code. The demo's qualification fixture, messaging, and calendar operations are simulated. Intentional live Gemini extraction sends an external API request; it is not used by the browser demo.

## Technology

Python 3.11/3.12, FastAPI, Pydantic v2, SQLAlchemy, SQLite, HTTPX, Google Gemini API adapter, pytest, Ruff, JSON Schema, Mermaid, and a lightweight static browser interface served by FastAPI.

## Repository map

| Path | Contents |
| --- | --- |
| `app/` | API, domain models, repositories, adapters, safety and workflow services, browser demo |
| `prompts/` | Frozen, versioned qualification prompts and prompt documentation |
| `schemas/` | Structured `Qualification` JSON Schema |
| `evaluation/datasets/` | Frozen synthetic cases and manifest |
| `evaluation/` | Offline/live runner, metrics, reporting, validator, and audits |
| `evaluation/results/` | Historical, corrected, offline, and paired evidence plus request ledger |
| `scripts/` | Demo, workflow, recovery, packaging, smoke-test, and security utilities |
| `tests/` | Unit and integration tests with synthetic fixtures |
| `docs/` | Setup, architecture, product, rubric, evaluation, safety, and submission docs |
| `reports/` | Step reports, transfer evidence, QA, and release readiness |

## Prerequisites and setup

Use Windows PowerShell, Python 3.11 or 3.12, and network access only for the initial dependency installation. This repository includes a guided setup that preserves an existing `.env` and uses the local project environment where possible.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\Setup.ps1
```

The setup script creates or reuses a virtual environment, installs the project and dev dependencies, checks imports, and validates the frozen dataset. For manual setup:

```powershell
py -3.12 -m venv .venv
$Python = '.\.venv\Scripts\python.exe'
& $Python -m pip install -e '.[dev]'
Copy-Item .env.example .env  # only if .env does not already exist
```

Never overwrite an existing `.env`. Keep credentials there or in process environment variables; `.env` is ignored by Git. The process environment takes precedence over values loaded from `.env`. Default provider configuration is fake/offline. See [beginner setup](docs/beginner_setup.md) and [environment configuration](docs/environment_setup.md).

## Quick start: offline and live modes

### Offline demo

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\Start.ps1
```

This executes synthetic scenarios using `FakeLLMClient`, isolated SQLite databases, and simulated messaging/calendar adapters. To launch the browser interface:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\Start.ps1 -Mode Api -Port 8001
```

Open [http://127.0.0.1:8001/demo](http://127.0.0.1:8001/demo). The API documentation is at `http://127.0.0.1:8001/docs`. Use a free local port if 8001 is occupied. The browser demo never uses Gemini and does not send messages or book real meetings. Detailed navigation is in the [browser demo guide](docs/browser_demo.md) and [demo walkthrough](docs/demo_script.md).

### Intentional live Gemini extraction

Set `LLM_PROVIDER=gemini`, `LLM_MODEL=gemini-3.5-flash-lite`, and a private `LLM_API_KEY` in `.env` or the process environment only when intentionally making provider requests. The project has a real Gemini adapter and a [smoke-test script](scripts/smoke_test_llm.py). Live requests consume provider quota and may incur charges; ordinary demo and test commands do not call Gemini. No live evaluation is run by these setup commands.

## Configuration

| Variable | Purpose/default |
| --- | --- |
| `DATABASE_URL` | Local SQLite database URL; default is source-configured. |
| `LLM_PROVIDER` | `fake` in safe local configuration; `gemini` for intentional external requests. |
| `LLM_MODEL` | Model identifier; recorded comparison used `gemini-3.5-flash-lite`. |
| `LLM_API_KEY` | Private Gemini key; never commit or print it. |
| `LLM_MAX_ATTEMPTS` | Bounded extraction attempts. |
| `QUALIFICATION_MAX_CLARIFICATION_ROUNDS` | Bounded clarification rounds. |
| `MAX_AUTOMATED_MESSAGES_PER_LEAD` | Per-lead outbound cap. |

Configuration loads the project `.env`; explicit process variables take precedence. See [.env.example](.env.example) and [environment setup](docs/environment_setup.md).

## API and example requests

Start the API with `Start.ps1 -Mode Api -Port 8001`. FastAPI serves Swagger at `/docs` and OpenAPI at `/openapi.json`. Implemented routes include `GET /`, `GET /health`, `POST /api/v1/webhooks/website`, and `POST /api/v1/webhooks/instagram`; the browser demo adds local-only `/api/demo/*` routes.

Example website capture (request shape is also in [`tests/fixtures/website_lead.json`](tests/fixtures/website_lead.json)):

```powershell
$Body = Get-Content .\tests\fixtures\website_lead.json -Raw
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8001/api/v1/webhooks/website -ContentType 'application/json' -Body $Body
```

Example Instagram capture:

```powershell
$Body = Get-Content .\tests\fixtures\instagram_lead.json -Raw
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8001/api/v1/webhooks/instagram -ContentType 'application/json' -Body $Body
```

Valid captures return HTTP 202 with an event receipt. Capture persists the event and resolves identity; a separate workflow invocation performs qualification and routing. See [lead capture docs](docs/lead_capture.md). Repeated external event IDs are safely rejected; missing event IDs do not provide webhook replay identity.

## Scoring and routing

The ten-point deterministic rubric assigns need/relevance 0–3, timeline 0–2, budget clarity 0–2, decision authority 0–1, business context 0–1, and consultation intent 0–1. HOT requires 7–10 plus specific need and near-term evidence, and either an explicit budget or decision authority. WARM is 4–6 or a high score without all HOT gates. COLD is 0–3. Low confidence (at or below 0.65) routes to human review. Unknown information is not fabricated and generally earns no points. Read the [one-page scoring rubric](docs/one_page_scoring_rubric.md) and [scoring implementation notes](docs/scoring_rubric.md).

## CRM, deduplication, safety, and reliability

SQLite persists the normalized lead, identities, source events, qualification, score, status, activity, actions, errors, and masked audit metadata. Exact normalized email/phone and channel-scoped Instagram identities support resolution. Conflicting identities are not merged automatically and require review. See [deduplication behavior](docs/deduplication.md) and [database schema](docs/database_schema.md).

Opt-outs block extraction or later automated outreach where applicable. Sensitive requests, complaints, legal threats, suspected prompt injection, identity conflicts, and low-confidence cases can require human review. Before sending, the workflow rechecks opt-out, lead status, message caps, and action idempotency. Retry attempts are bounded; uncertain external outcomes are escalated. SQLite has concurrent-writer limits, and the open demo-booking P2 is recorded in [known issues](docs/known_issues.md).

The browser demonstration has **simulated messaging and simulated consultation booking**. It records local action state; it does not contact Instagram, send real messages, create calendar events, or create Teams meetings. `FakeLLMClient` is used for the browser demo. The Gemini adapter is a separate, intentional live mode.

## Testing and reproducibility

```powershell
& .\.venv\Scripts\python.exe -m pytest -q
& .\.venv\Scripts\python.exe -m ruff check .
& .\.venv\Scripts\python.exe evaluation\validate_dataset.py
& .\.venv\Scripts\python.exe -m evaluation.runner --prompt both --provider fake --model fake --output-dir evaluation/results/offline_local --preflight-attempts 0
```

The offline harness is for synthetic workflow paths, not live model quality. The dataset validator checks the frozen JSONL and expected hash. For recovery operations, use `python -m scripts.recover --help` and read [reliability and recovery](docs/reliability_and_recovery.md).

## Evaluation summary

The frozen version 1 dataset contains **40** synthetic scenarios (36 independent inquiries and four replay/identity cases). Ground truth was manually assigned using the documented rubric and independently of application scores or model outputs. The evaluation projection sends only the case input to the model, not expected labels, rationales, or workflow setup.

The corrected live run is **partial**: 27/80 planned case-prompt results completed before Gemini HTTP 429, with 13 matched cases. On those same 13 paired cases, v1 accuracy was 6/13 (46.15%) and v2 was 5/13 (38.46%); HOT recall was 5/8 (62.5%) for each. The sample has no COLD cases and is too small to establish a prompt winner. Offline fake execution completed 80/80; separate deterministic duplicate and opt-out audits each passed 4/4. These offline counts are not live model predictions. The persistent ledger is 52/150 attempts used; provider quota and reset status are separate and unknown.

The [evaluation report](docs/evaluation_report.md) includes paired confusion matrices, extraction/routing metrics, performance, limitations, and failure analysis. The [live resume command](docs/final_submission_checklist.md) is for a later intentional run after checking quota; this repository does not automatically make provider calls.

## Known limitations and next improvements

- Live evaluation is incomplete; HTTP 429 interrupted it, and quota category/reset are unknown.
- The paired comparison has only 13 HOT/WARM cases and no COLD support.
- HOT recall in the paired sample is 62.5%, below the proposed 90% target; clarification timing also contributes missing predictions.
- SQLite concurrent writers can conflict; the demo booking API returns a sanitized 503 under lock contention and requires status checking before retry.
- Messaging and calendar behavior is simulated; no delivery or booking guarantee is established.
- Safety matching, confidence, audit redaction, and exact-string extraction metrics have documented limits.

Production work would include a reviewed sales dataset, calibrated confidence, broader multilingual safety tests, provider-side delivery reconciliation, authenticated channel adapters, scheduled recovery, retention controls, and a production database. Those items are not claimed as implemented.

## AI assistance disclosure

ChatGPT-assisted planning and Codex-assisted implementation, testing, documentation, and failure investigation are recorded in the [AI assistance disclosure](docs/ai_assistance_disclosure.md). The candidate should review the disclosure and reflection and confirm personal-contribution statements before submission.

## Assignment Deliverables

| Deliverable | Description | Link |
| --- | --- | --- |
| Working application | FastAPI backend, workflows, CLI, browser UI | [Application](app/) |
| Setup guide | Guided install, configuration, troubleshooting | [Beginner setup](docs/beginner_setup.md) |
| Workflow diagram | Implemented capture-to-action flow | [Mermaid diagram](docs/workflow_diagram.md) |
| Versioned prompt pack | Default v1 and comparison v2; frozen source files | [Prompt guide](prompts/README.md), [v1 prompt](prompts/qualification_v1.txt), [v2 prompt](prompts/qualification_v2.txt) |
| Structured output schema | Qualification contract | [JSON Schema](schemas/qualification.schema.json) |
| One-page scoring rubric | Actual deterministic scoring and safety gates | [Markdown](docs/one_page_scoring_rubric.md), [PDF](docs/scoring_rubric.pdf) |
| Synthetic dataset | Frozen 40-case dataset, manifest, labels | [JSONL](evaluation/datasets/lead_cases_v1.jsonl), [manifest](evaluation/datasets/dataset_manifest_v1.json) |
| Evaluation harness | Runner, metrics, validator, report code | [Evaluation package](evaluation/), [dataset validator](evaluation/validate_dataset.py) |
| Evaluation report | Live/offline separation, matrices, comparison, failure analysis | [Report](docs/evaluation_report.md) |
| Mini PRD (1–2 pages) | Product scope, requirements, risks, proposed KPIs | [Markdown](docs/mini_prd.md), [PDF](docs/mini_prd.pdf) |
| Half-page reflection | Candidate-review draft; personal statements require confirmation | [Markdown](docs/reflection.md), [PDF](docs/reflection.pdf) |
| AI assistance disclosure | Development-tool transparency | [Disclosure](docs/ai_assistance_disclosure.md) |
| Demo guide | Browser workflow and narration | [Browser guide](docs/browser_demo.md), [walkthrough](docs/demo_script.md) |
| Final QA report | Verified local status and open limitations | [Release readiness](reports/FINAL_RELEASE_READINESS.md) |
| Assignment traceability | Requirement-by-requirement evidence and remaining manual work | [Deliverables checklist](reports/ASSIGNMENT_DELIVERABLES_CHECKLIST.md) |

## Further project documentation

- [Architecture](docs/architecture.md) · [API capture](docs/lead_capture.md) · [Qualification](docs/qualification.md) · [Safety and privacy](docs/guardrails_and_privacy.md)
- [Project status](docs/project_status.md) · [Known issues](docs/known_issues.md) · [Final submission checklist](docs/final_submission_checklist.md)

## Publication and submission status

The [GitHub repository](https://github.com/Arya-code2005/prewise-lead-automation) was verified public on 18 December 2026. Its published `main` matched local checkpoint `5c6978c`; the current documentation follow-ups remain local. Video recording/upload, candidate review of the reflection and disclosure, publishing the reviewed changes, and official assignment submission remain manual. See the [final submission checklist](docs/final_submission_checklist.md).
