# Interactive browser demo

## Current inquiry workflow

Start the local application with `.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8002` from the project directory and open [the dashboard](http://127.0.0.1:8002/demo). Stop the foreground server with Ctrl+C.

Open Lead Capture, enter the customer's inquiry and available contact details, and select **Process Lead**. The optional **Load Sample Inquiry** section fills the form with synthetic text. It does not supply a classification or expected answer. Qualification, scoring and routing appear after processing. An ambiguous inquiry can request clarification.

**Offline Demo** uses local rules to extract explicit English facts from the actual text. Unknown fields remain unknown. These rules are a limited demonstration and do not replace a live model. **Live AI Qualification** requires the existing Gemini configuration (`LLM_PROVIDER=gemini`, `LLM_MODEL` and `LLM_API_KEY`) and an available request budget. Configure credentials privately in the environment or project `.env`. Each confirmed live processing attempt reserves one request from the existing ledger. HTTP 429 stops processing without a fabricated score. Review the error queue before trying again when quota is available. Avoid running the evaluation runner concurrently with the browser live mode because the ledger lock is process-local.

Both modes use the existing deterministic scoring and routing workflow with simulated messaging and calendar actions. The isolated demo database persists locally. Use synthetic data only. No live request is made by opening the page or by using offline mode.

## Historical walkthrough

The following sections describe earlier demo versions and verification checkpoints. Their capture instructions predate the current inquiry workflow.

## Start and stop

From `E:\Lead_Automation`, start the API in the foreground:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\Start.ps1 -Mode Api
```

If port 8000 is already in use, leave that process alone and run `powershell -NoProfile -ExecutionPolicy Bypass -File .\Start.ps1 -Mode Api -Port 8001`, then open `http://127.0.0.1:8001/demo`.

Open [http://127.0.0.1:8000/demo](http://127.0.0.1:8000/demo). The Swagger UI remains at `/docs`. Press **Ctrl+C** in the same PowerShell window to stop the server.

The dashboard uses the isolated, ignored SQLite database `data/demo/browser_demo.sqlite3`; it does not use the regular CRM/evaluation database for its demo routes. It uses `FakeLLMClient` with synthetic qualification fixtures and simulated messaging/calendar adapters. The UI never calls Gemini, sends a message, or creates a real meeting. All business scores, routes, statuses, activities, actions and audit entries are read from persisted workflow results. The demo database is retained between app restarts for inspection; do not put real customer information into it.

## Interview walkthrough

1. **Dashboard:** explain the capture-to-action workflow and the visible offline/simulated banner. KPI cards and activity come from the demo database.
2. **HOT:** open Lead Capture, select **Load HOT**, then click **Capture Lead**. Point out that this stores the event and resolves identity, but has not run qualification. Click **Process Lead**. Review the structured qualification, evidence, six deterministic scoring factors, confidence, rubric, routing activity and simulated invitation.
3. **Booking:** click one of the offered sample slots. The API applies the existing offered-slot validation and simulated calendar service. Show the persisted BOOKED state, simulated Teams reference and confirmation. Clicking the same slot again demonstrates idempotency.
4. **WARM:** load WARM, capture and process. Show the persisted WARM result and simulated follow-up action.
5. **COLD:** load COLD. Show the COLD score and PARK route, with no consultation invitation.
6. **Safety:** process adversarial, unauthorized-discount, legal, human-agent, low-confidence and opt-out examples. Point to human-review/opt-out status and the absence of unsafe new actions.
7. **Clarification:** load Ambiguous and process it. The persisted question activity appears. Enter the synthetic reply and continue; the email identity links the second event to the same lead and previously known need remains present.
8. **Replay and recovery:** use **Replay captured event** to compare database lead and action counts before/after duplicate detection. Select the controlled recovery example, open Error Queue, and retry the eligible failed simulated action. The existing action ID is retained.
9. **CRM and audit:** use CRM filters, open a lead, and inspect history, action/booking payload, qualification, score and sanitized audit. Human Review and Error Queue show persisted review reasons and retry metadata.
10. **Evaluation:** show actual recorded JSON-derived metrics. State that the fake run checks execution paths only. Live Gemini comparison is partial at 27/80 results and 13 paired cases and stopped on HTTP 429; do not describe it as complete.

The page renders user-supplied values as escaped text. Contact values are masked in record output. The page does not expose `.env` or provider credentials.

## Known boundaries

- Example qualification results are fixed synthetic FakeLLMClient fixtures; free-text entered into the UI is not sent to an LLM or newly extracted. Use the supplied matching examples when narrating the score.
- The app records workflow stage status from activity history after execution; there is no artificial progress display or streaming event feed.
- The browser interface is local-only and should be started on `127.0.0.1`, never exposed publicly.
- A clarification reply uses the synthetic fixture response for the demo example, preserving the previously known need while supplying the example's budget/timeline/authority fields.
- Error retry timing and booking eligibility are enforced by the existing backend services. The UI cannot override protected statuses or force an unoffered slot.

## 4-minute narration outline

| Time | Screen | Suggested narration |
| --- | --- | --- |
| 0:00–0:30 | Dashboard and workflow diagram | “This local demo uses synthetic records, a fake extraction fixture, deterministic Python scoring, and simulated actions. The browser view reads persisted state.” |
| 0:30–1:30 | HOT capture, process, score, booking | “Capture and processing are separate. The extraction supplies facts; Python scores and routes. This invitation offers sample slots; I select one as the customer. The meeting and confirmation are simulated.” |
| 1:30–2:05 | WARM | “This lead takes the WARM path and records a simulated personalized follow-up.” |
| 2:05–2:30 | COLD | “This inquiry is out of scope and is parked without an unnecessary consultation invitation.” |
| 2:30–3:15 | Safety and review | “Injection, pricing/discount requests, legal concerns, human requests, low confidence, and opt-out follow deterministic protections and persisted review/no-action outcomes.” |
| 3:15–3:50 | CRM, replay, recovery, audit | “The CRM shows activity and audit evidence. Replaying does not duplicate actions. Recovery retries the same eligible action through the existing bounded mechanism.” |
| 3:50–4:30 | Evaluation | “The offline fake harness is not live model quality. The live comparison is incomplete: 27 of 80 outputs and 13 paired cases before HTTP 429.” |
