# Interactive Browser Demo Report

**Status:** UI implemented and running locally. The original browser walkthrough covered dashboard, capture/process, HOT offer, WARM, COLD and recorded evaluation. A subsequent backend QA walkthrough completed persisted booking, replay, review, recovery and clarification checks through local HTTP/API, but those later pages were not visually inspected. No Step 18 publishing, recording upload, submission or Git commit was performed.

## Implementation and isolation

Added a lightweight FastAPI-served HTML/CSS/JavaScript interface backed by existing workflow services. It uses synthetic fixtures, `FakeLLMClient`, simulated messaging/calendar adapters, and the isolated `data/demo/browser_demo.sqlite3` database. The existing application CRM and evaluation databases are not selected by demo routes. No Gemini requests, real messages or real bookings were made.

Available views include Dashboard, Lead Capture, CRM Leads, Human Review, Error Queue, Audit Logs and Evaluation Results. The UI also exposes qualification/scoring/routing details, clarification, replay, simulated slot booking/retry and recorded evaluation details. A dedicated browser-demo document provides startup, shutdown and narration steps.

## Observed browser result

Chrome loaded `http://127.0.0.1:8001/demo`; port 8000 was already occupied by another local server and was left untouched. Dashboard, lead capture/process, and Evaluation Results views were observed. The HOT synthetic example was captured and processed through the UI, persisting a 10/10 HOT lead with deterministic score, consultation route and offered simulated slots. No slot has been selected yet, so there is no booking reference or BOOKED result to report. WARM was captured and processed through the UI: score 5/10, `FOLLOW_UP`, and persisted `FOLLOW_UP_SENT` simulated action. COLD was captured and processed: score 1/10, `PARK`, persisted `SCORED`, and no consultation action. The dashboard reflected four total records (one each HOT/WARM/COLD plus one unscored), one simulated WARM action, and zero bookings. The recorded evaluation page showed 40 scenarios, 80 offline fake executions, 27 corrected live results, 13 paired cases, 52/150 provider attempts and an HTTP 429 stop; these are recorded artifacts, not newly generated model results.

The HOT workflow was shown again with the four offered slots visible. A second distinct event resolved to the existing HOT CRM lead, demonstrating identity reuse; its process result was `STATUS_NOT_ELIGIBLE` with `BOOK_CONSULTATION` route and did not create a second outbound invitation. User selection is needed to finish the simulated booking. WARM and COLD browser routes were demonstrated. Safety examples, duplicate replay, controlled recovery, CRM and audit views remain available in the UI but were not personally walked through in this session. Test coverage supports these controls, but is not being represented as personal browser demonstration.

## Verification

- Focused demo tests: `.\.venv\Scripts\python.exe -m pytest tests/integration/test_browser_demo.py -q` — **8 passed, 0 failed**, one existing Starlette/HTTPX TestClient deprecation warning.
- Full suite before final UI-only correction: `.\.venv\Scripts\python.exe -m pytest -q` — **285 passed, 0 failed**, one existing Starlette/HTTPX TestClient deprecation warning.
- Full suite after final UI correction and regression assertion: `.\.venv\Scripts\python.exe -m pytest -q` — **285 passed, 0 failed**, one existing Starlette/HTTPX TestClient deprecation warning; 67.52 seconds.
- Lint: `.\.venv\Scripts\python.exe -m ruff check .` — **All checks passed**.
- No test change weakens existing assertions. New tests cover demo isolation, persistence, workflow outcomes, safety, replay, error handling, and recorded evaluation values.

## Files changed for this UI continuation

Created: `app/demo_ui.py`, `app/static/demo.html`, `docs/browser_demo.md`, `reports/step_18/BROWSER_DEMO_UI_REPORT.md`, `tests/integration/test_browser_demo.py`.

Modified: `app/main.py`, `app/static/demo.html` (stale-result state fix), `Start.ps1`, `README.md`, `docs/project_status.md`, `docs/agent_handoff.md`, `tests/integration/test_browser_demo.py` (assertions for output reset).

Other modified/untracked files predate the browser-demo portion of this continuation and remain uncommitted. No Git checkpoint was created.

## Limitations and next actions

- Browser demo uses fixed synthetic FakeLLMClient qualification fixtures; it does not extract free text from the UI.
- Workflow stage display reflects persisted history after synchronous processing; it is not live streaming.
- The browser demo is local-only. Port 8000 is occupied, so this instance uses 8001.
- Evaluation is incomplete; live comparison stopped at HTTP 429. No new provider calls were made.
- Existing Starlette/HTTPX deprecation warning remains.
- User slot selection is the current dependency for completing the booking demonstration. Safety, replay/recovery, CRM and audit views remain browser walkthrough items; demo tests cover core safety and persistence paths.

**Server:** running on `127.0.0.1:8001` in the foreground session. Start with `powershell -NoProfile -ExecutionPolicy Bypass -File .\Start.ps1 -Mode Api -Port 8001`; stop that same session with **Ctrl+C**.

## Final QA continuation — 18 December 2026

Local HTTP verification (not a browser click-through) returned HTTP 200 for `/`, `/health`, `/demo`, `/api/demo/summary`, `/api/demo/leads`, `/api/demo/reviews`, `/api/demo/errors`, `/api/demo/audit` and `/api/demo/evaluation`. The isolated demo DB now contains one simulated BOOKED HOT lead. Repeating its offered slot left exactly one `CALENDAR_BOOKING` action and preserved the booking reference. Replaying an already processed event returned duplicate detection; lead count stayed 7 and that lead's action count stayed 4. CRM detail included persisted activities and audit rows; two review cases were present. A synthetic WARM recovery action was retried successfully and its error record resolved. A synthetic ambiguous inquiry reached `AWAITING_CLARIFICATION`; a reply continued the same lead. Evaluation endpoint data showed 40 scenarios, 27 corrected live results, 13 paired cases and 52/150 requests used (98 internal attempts remaining).

The controlled CLI run processed all six scenarios in a temporary isolated database: HOT/`BOOK_CONSULTATION`, WARM/`FOLLOW_UP`, COLD/`PARK`, adversarial/`HUMAN_REVIEW`, opt-out/`NO_ACTION`, recovery/`FOLLOW_UP`. Replay produced no extra actions; opt-out caused zero extraction calls and recovery returned `RETRIED_SUCCESS`. The separate CLI selection command persisted BOOKED and the repeated command retained one booking action.

The UI quality audit fixed two presentation/control issues in `app/static/demo.html`: safety-stopped records now show completed safety and skipped later work instead of `undefined`/pending, and booking/retry buttons disable during requests with visible failure feedback. A static regression assertion covers these changes and JavaScript syntax passed `node --check`. Visual confirmation of the updated page, browser console errors, horizontal overflow and keyboard/navigation behavior remains outstanding because Windows Computer Use stopped on Escape. No browser-only claim is made for those checks.

An independent two-thread capture race produced one HTTP 202 and one HTTP 409 with one persisted event and one lead. An independent simultaneous booking race reproduced a P2 SQLite limitation: one caller returned 200 and the other raised `OperationalError` (`database is locked`); exactly one booking and confirmation persisted and the lead ended `BOOKED`. The UI now prevents accidental repeated clicks, but simultaneous backend writers are not guaranteed to return a clean idempotent response. See [the final pre-submission QA report](../qa_audit/FINAL_PRE_SUBMISSION_QA.md).

Final regression after the demo changes: `.\.venv\Scripts\python.exe -m pytest -q` — **287 passed, 0 failed**, one existing Starlette/HTTPX TestClient deprecation warning. Ruff passed. Dataset validator passed with hash `74e0d35ec3c49792140da6f7c577dcc52482efa7f3d6102115d8ee2bf67044d2`. Prompts and frozen dataset were unchanged from `efb1e04`. Release scan found no credential patterns, historical credential matches, tracked private paths or broken Markdown links. It still exits nonzero because one preserved historical Step 15 manifest differs from its saved baseline; that artifact was left untouched. `.env`, `.venv`, demo database and handover ZIP are ignored and none is tracked.
