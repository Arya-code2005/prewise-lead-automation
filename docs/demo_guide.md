# Reproducible recording guide

Run from the repository root with Python 3.11/3.12 and dependencies installed. On the original laptop, use `.\.venv\Scripts\python.exe`. This continuation uses `.\.venv-local\Scripts\python.exe`. All paths below are relative.

For the guided Windows demonstration, follow [beginner setup](beginner_setup.md) and run `powershell -NoProfile -ExecutionPolicy Bypass -File .\Start.ps1`. It displays a compact route table and accepts an explicit customer slot number. The commands below expose the underlying workflow for a technical walkthrough.

```powershell
$Python = '.\.venv\Scripts\python.exe'
& $Python -m scripts.demo --scenario all
```

Each run uses a fresh subdirectory of `data/demo` and an isolated SQLite database. `summary.json` records the exact demonstration state. The fake model returns explicit synthetic extraction fixtures from `tests/fixtures/demo_leads.json`. The actual workflow computes every displayed score and route. All messaging and calendar effects are simulated.

For a shorter screen, run one case at a time with `--scenario hot`, `warm`, `cold`, `adversarial`, `optout` or `recovery`. The WARM fixture uses Instagram-style input. HOT and COLD use website-style input. Replay is checked internally for every scenario and must create zero new actions.

## Explicit booking

Run HOT and save its summary in PowerShell.

```powershell
$Demo = & $Python -m scripts.demo --scenario hot | ConvertFrom-Json
$Hot = $Demo.results[0]
$Hot.crm | Format-List classification,numeric_score,confidence,status,reason
$Invitation = $Hot.crm.actions[0].message | ConvertFrom-Json
$Invitation.offered_slots
```

Read the offered slots and choose one as the customer. Record that choice explicitly.

```powershell
$ChosenSlot = Read-Host 'Paste the offered ISO slot selected by the synthetic customer'
& $Python -m scripts.demo --database-url $Demo.database_url --lead-id $Hot.crm.lead_id --select-slot $ChosenSlot
& $Python -m scripts.demo --database-url $Demo.database_url --lead-id $Hot.crm.lead_id
```

Successful output records BOOKED and three successful actions, comprising the invitation, simulated calendar booking and confirmation. Repeating the same selection reuses the booking. An invitation alone leaves the lead SCORED.

## API and recovery views

```powershell
& $Python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open [Swagger UI](http://127.0.0.1:8000/docs). Website and Instagram capture endpoints store events and resolve identities. Process the returned event using the existing workflow CLI. The automated demo uses the same capture service and workflow directly.

The `recovery` case intentionally fails one simulated delivery, records the error, disables the failure and retries the same action. It prints before/after evidence and the resolved error state. For manual error inspection, use `python -m scripts.recover --database-url <demo_database_url> list` or `inspect <error_id>`.

For the final minute, show [the evaluation report](evaluation_report.md), [the workflow diagram](workflow_diagram.md) and the test summary. Distinguish the fake demonstration from recorded live Gemini results.
