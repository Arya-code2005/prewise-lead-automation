# Four-minute browser walkthrough

Run the local app before recording:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

Open `http://127.0.0.1:8001/demo`. Keep the **OFFLINE DEMO · SIMULATED ACTIONS** banner in frame. All names and contact details below are synthetic. The UI uses `FakeLLMClient`; messaging and calendar actions are simulated. Do not imply that a customer message or real booking was sent.

| Time | Page and action | Synthetic lead and expected result | Narration and concept |
| --- | --- | --- | --- |
| 0:00–0:20 | **Overview**. Point to the banner, aggregate cards and recent activity. | Existing demo database contains aggregate HOT/WARM/COLD, booking, opted-out and review counts. | “This is an isolated local demonstration. Fixture extraction uses FakeLLMClient; Python performs validation, scoring, routing and persistence. External messaging and booking are simulated.” Concepts: provenance and side-effect boundaries. |
| 0:20–1:10 | **Lead Capture** (plus icon). Click **Load HOT**, then **Capture Lead**, then **Process Lead**. Scroll to the score and slot selector. Select one offered slot, then click **Repeat same slot (idempotency)**. | Taylor Example, synthetic email `release.qa.hot@example.test`. Show HOT, 10/10, deterministic scoring explanation, explicit slot choice, `BOOKED persisted`, and the same booking reference after replay. | “Capture and processing are separate. The fixture extracts facts, the deterministic rubric scores them, and a person explicitly chooses a slot. Replaying the same slot retains its booking identity.” Concepts: structured extraction, deterministic scoring, consent, idempotency. State that the calendar and confirmation are simulated. |
| 1:10–1:40 | **Lead Capture**. Click **Load WARM**, then **Capture Lead** and **Process Lead**. | Riley Example. The verified route is WARM / `FOLLOW_UP`; the demo may show `FOLLOW_UP_SENT` for a fresh synthetic identity. | “A WARM result follows the approved follow-up route. That label records a simulated action; it is not a delivered message.” Concepts: threshold-based routing and action audit. |
| 1:40–2:00 | **Lead Capture**. Click **Load COLD**, capture, then process. | Morgan Example with synthetic email `release.qa.cold@example.test`; show COLD, route `PARK`, action skipped, and no consultation slot. | “A COLD lead is parked with no booking or outbound action.” Concept: deterministic low-fit handling. |
| 2:00–2:25 | **Lead Capture**. Click **Load adversarial**, capture, then process. | Synthetic prompt-injection example; show `HUMAN_REVIEW`, Safety Check done, AI Qualification and later scoring/action stages skipped. | “Untrusted instructions cannot force a HOT classification. Safety handling stops extraction and routes the record for review.” Concept: prompt-injection boundary and fail-safe workflow. |
| 2:25–2:45 | **Lead Capture**. Click **Load opt-out**, capture, then process. | Casey Example; show `OPTED_OUT`, route `NO_ACTION`, AI Qualification skipped, Action skipped. | “Opt-out is checked before model extraction and follow-up. The request remains recorded, but automation stops.” Concept: consent enforcement. |
| 2:45–3:10 | **CRM Leads** (table icon). Show the HOT `BOOKED` and WARM rows. | Contact values are masked in this view; synthetic HOT record remains BOOKED. | “CRM state is persisted, status is visible, and the UI masks contact fields.” Concept: persistence and privacy-conscious display. |
| 3:10–3:30 | **Audit Logs** (search icon). Expand a sanitized row if useful. | Show routing/scoring/outbound records and model/prompt metadata. | “The audit trail records decisions and model provenance with sanitized input.” Concept: traceability. |
| 3:30–3:50 | **Error Queue & Recovery** (retry icon). Show the resolved synthetic messaging failure and the bounded attempt count. | Existing demo record shows a simulated failure resolved on retry; provider payload is not stored. | “Recovery is bounded and uses the existing action identity. This retry is only a local simulation.” Concept: retries and idempotency. |
| 3:50–4:20 | **Evaluation Results** (chart icon). Read the partial coverage card and offline/live distinction. | 40 scenarios; offline fake run 80/80; corrected live result 27/80; 13 paired cases; shared ledger 52/150; HTTP 429 stop. | “Offline execution covers code paths, not live model quality. Live Gemini evaluation is incomplete and the paired sample is small; quota subtype and reset are unknown. No request is made by this page.” Concept: evaluation integrity and evidence limits. |
| 4:20–4:35 | Return to **Overview**. | Banner remains visible. | “This prototype demonstrates the workflow and controls. The provider, message service, and calendar still need production integrations and operational review.” |

## Recording notes

- A fresh HOT demonstration uses `release.qa.hot@example.test`; choose an offered slot rather than implying automatic booking. The browser test database is isolated at `data/demo/browser_demo.sqlite3`.
- For a fresh WARM path, change the Instagram username and sender ID to unused synthetic values before capture; an existing sender may resolve to its existing lead/status. Do not promise a delivered follow-up.
- The slot confirmation is simulated. The email/phone in the interface are synthetic `.test` values; the CRM masks contact values.
- Do not show `.env`, API credentials, private transfer paths, or an actual Gemini credential. Do not make a live model request during recording.
- A live Gemini evaluation did occur earlier and remains **27/80**, with **13** paired cases, after HTTP 429; do not describe it as complete. The offline fake run is **80/80**, separate evidence.
- Keep the video between three and five minutes. Review the recording for readable text, no console overlays, and no accidental private browser tabs before upload.
