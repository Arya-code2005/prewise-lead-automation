# Prewise Lead Automation

A local lead-operations workflow for the Prewise Digital AI Engineer assignment. Website and Instagram-style inquiries become validated CRM records, evidence-backed qualification, deterministic HOT/WARM/COLD scores and simulated follow-ups or human handovers.

The LLM extracts facts. Python owns scoring, state transitions, safety checks and actions. All customer data in examples and evaluation is synthetic. Messaging and calendar adapters simulate external effects.

## Quick start

For a new Windows teammate, the [beginner setup guide](docs/beginner_setup.md) provides the guided installer, offline demo and troubleshooting. From the project folder, run `powershell -NoProfile -ExecutionPolicy Bypass -File .\Setup.ps1`, then run the same command with `Start.ps1`.

Use Python 3.11 or 3.12 and run commands from the repository root.

```powershell
py -3.12 -m venv .venv
$Python = '.\.venv\Scripts\python.exe'
& $Python -m pip install -e '.[dev]'
Copy-Item .env.example .env
& $Python -m scripts.demo --scenario all
```

Copy `.env.example` only when creating a new configuration. Retain existing private credentials. For this transferred project, see [returning to the original laptop](docs/return_to_original_laptop.md). The original root is `E:\Lead_Automation`. The continuation used an ignored `.venv-local` because the transferred interpreter launcher refers to the original laptop.

`Update-LeadAutomation.ps1` updates an existing checkout from the handover ZIP with a verified full backup and protected configuration/environment/Git checks. The [transfer guide](docs/return_to_original_laptop.md) gives its single-command usage and failure handling.

## Architecture

```mermaid
flowchart LR
    A[Website and Instagram] --> B[Capture and normalize]
    B --> C[SQLite events and identity resolution]
    C --> D[Explicit workflow trigger]
    D --> E[Opt-out and safety checks]
    E --> F[LLM extraction and schema validation]
    F --> G[Clarify or score with Python]
    G --> H[HOT slot invitation]
    H --> I[Explicit customer selection]
    I --> J[Simulated booking]
    G --> K[WARM approved follow-up]
    G --> L[COLD park]
    E --> M[Human review or opted out]
    G --> M
    F --> N[Bounded retry and error queue]
    N --> O[Operator recovery]
    J --> P[Activity and masked audit]
    K --> P
    L --> P
```

The [complete diagram](docs/workflow_diagram.md) includes failure and recovery paths. FastAPI performs capture and identity resolution. Explicit CLI/service execution then processes the event through qualification and action. Recovery and clarification expiry are operator-triggered.

## Configuration

| Variable | Default or purpose |
| --- | --- |
| `DATABASE_URL` | `sqlite:///./data/leads.db`, relative to the working directory. |
| `LLM_PROVIDER` | `fake` in the example configuration. |
| `LLM_MODEL` | `gemini-3.5-flash-lite` for the recorded live comparison. |
| `LLM_API_KEY` | Private key for an explicitly selected Gemini run. |
| `LLM_MAX_ATTEMPTS` | Production extraction default of three bounded attempts. |
| `QUALIFICATION_MAX_CLARIFICATION_ROUNDS` | Two rounds, up to two questions each. |
| `MAX_AUTOMATED_MESSAGES_PER_LEAD` | Three outbound messages. |

The project loads `.env` from the source root. Process variables take precedence. Keep `.env` outside version control. `FakeLLMClient` runs offline. The demo supplies disclosed synthetic qualification fixtures to the actual workflow. Gemini makes real API requests. Provider failures remain visible through recovery/review.

## API capture and processing

```powershell
& $Python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open [Swagger UI](http://127.0.0.1:8000/docs). Routes are `GET /`, `GET /health`, `GET /openapi.json`, `POST /api/v1/webhooks/website` and `POST /api/v1/webhooks/instagram`.

In a second terminal, define `$Python` again and capture a lead.

```powershell
$Python = '.\.venv\Scripts\python.exe'
$Body = Get-Content tests\fixtures\website_lead.json -Raw
$Receipt = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/webhooks/website -ContentType application/json -Body $Body
$Receipt
& $Python -m scripts.run_workflow --provider fake --event-id $Receipt.event_id
```

## Interactive browser demonstration

Start the local API and open `http://127.0.0.1:8000/demo`. The dashboard is a lightweight FastAPI-served interface with explicit capture and processing steps, persisted CRM detail, qualification and deterministic scoring explanations, consultation slot selection, human review, recovery, sanitized audit views, and recorded evaluation artifacts. It binds to localhost when started with the command above.

The browser demo uses its own ignored SQLite file at `data/demo/browser_demo.sqlite3`. It always selects disclosed FakeLLMClient fixture responses and simulated message/calendar adapters; it never selects Gemini. Capture alone does not qualify or send an action. See [the browser demo guide](docs/browser_demo.md) for the interview sequence and safety boundaries.

For Instagram, use `tests\fixtures\instagram_lead.json` and the Instagram endpoint. Repeated supplied external event IDs return HTTP 409, invalid payloads return HTTP 422, and capture database errors return HTTP 503. Preserve external event IDs on retry. Without an external ID, separate calls create separate events. A payload fingerprint helper exists but capture does not enforce hash-based uniqueness.

`scripts.run_workflow` uses a fixed synthetic fake response for its selected scenario. Use `scripts.demo` for matched input/response fixtures. Select `--provider gemini` only for intentional live extraction. API capture alone sends no message.

## Persisted demonstration

```powershell
& $Python -m scripts.demo --scenario all
& $Python -m scripts.demo --scenario hot
& $Python -m scripts.demo --scenario warm
& $Python -m scripts.demo --scenario cold
& $Python -m scripts.demo --scenario adversarial
```

Every run creates an isolated database and summary beneath ignored `data/demo/`. Output includes actual qualification, score explanation, signals, confidence, CRM status, actions, audit counts and a replay check. `all` also demonstrates opt-out and failed-action recovery. HOT remains SCORED after its invitation until the customer selects an offered slot.

Copy the database URL, lead ID and an offered slot from output into the separate selection command.

```powershell
& $Python -m scripts.demo --database-url '<database_url>' --lead-id '<lead_id>' --select-slot '<offered ISO timestamp>'
& $Python -m scripts.demo --database-url '<database_url>' --lead-id '<lead_id>'
```

The first command represents explicit customer selection and records a simulated meeting. The second reads persisted state. See [demo instructions](docs/demo_guide.md), [narration](docs/demo_script.md) and [recording checks](docs/demo_checklist.md).

## CRM, scoring and safety

SQLite stores leads, identities, source events, qualification, scores, status, owner, timestamps, activity, outbound actions, errors and masked audit copies. Exact normalized email/phone and scoped Instagram identities support reuse. Identity conflicts require review. DUP-02/03 use documented normalized-identity fixtures because raw Instagram capture accepts sender fields.

The 10-point rubric covers need, timeline, budget clarity, authority, business context and consultation intent. HOT has additional specificity and evidence gates. Confidence at or below 0.65 requires review. See the [one-page rubric](docs/one_page_scoring_rubric.md) and [full rules](docs/scoring_rubric.md).

Opt-out blocks extraction and new outreach and suppresses eligible pending work. Complaints, legal threats, abuse, human requests and suspected injection require review. Approved templates constrain personalization. Each send rechecks opt-out, protected status, the message cap and action key. Step 13B corrected trailing STOP detection and preserved historical failure evidence.

## Tests and recovery

```powershell
& $Python -m pytest -q
& $Python -m ruff check .
& $Python evaluation\validate_dataset.py
& $Python -m scripts.recover --help
& $Python -m scripts.recover --database-url sqlite:///./data/leads.db list
& $Python -m scripts.recover --database-url sqlite:///./data/leads.db batch --dry-run
```

Use `inspect <error_id>` to review an error and `retry <error_id>` for a due eligible record. Uncertain pending actions are escalated. See [reliability and recovery](docs/reliability_and_recovery.md).

## Evaluation

The frozen dataset contains 40 scenarios, comprising 36 independent inquiries and four replay/identity cases. The corrected live run completed 27/80 case–prompt results before HTTP 429, including 13 matched completed cases. Paired accuracy was 6/13 for v1 and 5/13 for v2. Both had HOT recall of 5/8. The paired sample contains HOT and WARM cases and cannot establish COLD performance. V1 remains the default.

The offline fake harness completed 80/80 executions. Those outputs verify execution paths. Separate deterministic duplicate and opt-out audits passed 4/4 each. The shared ledger is 52/150 attempts used, leaving 98 internal attempts. Provider quota is separate.

```powershell
# Offline harness in a new output directory
& $Python -m evaluation.runner --prompt both --provider fake --model fake --output-dir evaluation/results/offline_local --preflight-attempts 0

# Intentional live resume after checking provider availability
& $Python -m evaluation.runner --prompt both --provider gemini --model gemini-3.5-flash-lite --resume --output-dir evaluation/results/continuation_dec18_live --request-budget 150 --preflight-attempts 0

# Regenerate the corrected run report
& $Python -c "from pathlib import Path; from evaluation.reporting import write_markdown; p=Path('evaluation/results/continuation_dec18_live'); write_markdown(p,p/'evaluation_report.md')"
```

Use `--resume` for an existing compatible directory. Preserve the shared ledger and historical artifacts. [The evaluation report](docs/evaluation_report.md) gives exact denominators, confusion matrices, comparison, failure analysis, latency and cost assumptions.

## Project layout and assumptions

`app/` contains domain, capture, persistence, adapters, workflows and safety. `scripts/` contains CLI entry points. `prompts/` and `schemas/` version extraction contracts. `evaluation/` contains frozen data, the harness and evidence. `tests/`, `docs/` and `reports/` retain verification and handoff context.

Scoring gates, message limits and clarification rounds are engineering choices. Confidence and safety matching are heuristic. SQLite limits concurrent writers. Simulated effects do not establish production delivery guarantees. The live comparison remains partial and misses the HOT-recall target. Candidate reflection review, video recording, public links and submission remain outstanding.

Demo video link is pending candidate recording and upload. Repository publication and official form submission remain candidate actions.

## Submission documents

- [Mini PRD](docs/mini_prd.md)
- [Two-page PRD PDF](docs/mini_prd.pdf)
- [One-page rubric PDF](docs/scoring_rubric.pdf)
- [Reflection draft](docs/reflection.md)
- [Reflection PDF draft](docs/reflection.pdf)
- [AI assistance disclosure](docs/ai_assistance_disclosure.md)
- [Versioned prompt pack](prompts/README.md)
- [Requirements traceability](docs/requirements_traceability.md)
- [Interview walkthrough](docs/interview_walkthrough.md)
- [Submission checklist](docs/final_submission_checklist.md)
- [Latest handoff](docs/agent_handoff.md)
- [Known defects and quality issues](docs/bug_status.md)
- [Final project report](reports/PROJECT_FINAL_REPORT.md)
