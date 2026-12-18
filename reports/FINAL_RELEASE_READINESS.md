# Final release readiness review

**Review date:** 18 December 2026  
**Base checkpoint:** `efb1e04`; current observed HEAD is `main` at `5c6978c`; `origin` is configured and local `main` tracks `origin/main`
**Review scope:** local QA, browser demo, evaluation evidence, security scan, and publication preparation. No feature or production-workflow changes were made. One local-demo API error mapping and its regression test were added.

## Readiness summary

Local verification is ready for candidate review. Git now records HEAD `5c6978c` (`feat: complete lead evaluation, interactive demo UI, safety fixes and release verification`); this commit appeared during the review, and I did not invoke a commit command. The index has three staged documentation paths; the working tree has four modified documentation paths, with `reports/FINAL_RELEASE_READINESS.md` present in both staged and unstaged diffs. `origin` points to `https://github.com/Arya-code2005/prewise-lead-automation.git`; local `origin/main` matches HEAD, but the remote server and visibility were not queried. Public publication state is therefore not verified; assignment submission is incomplete. The P2 SQLite race is contained by a sanitized conflict response, and the browser walkthrough found one P3 simulated-confirmation display issue.

## Files changed during this review

- `app/demo_ui.py`: translate SQLAlchemy operational errors during the local demo booking request to a sanitized HTTP 503 with a persisted-status check instruction.
- `tests/integration/test_browser_demo.py`: injected-lock regression verifies HTTP 503, no exception/credential text, and no booking created by the failed attempt.
- `docs/bug_status.md`, `docs/known_issues.md`, `docs/agent_handoff.md`, `docs/final_submission_checklist.md`, `docs/project_status.md`, `docs/demo_script.md`, and this report: record current verification, observed P3 display issue, P2 concurrency mitigation, and candidate actions.

## Findings

- **P0/P1:** None confirmed.
- **P2, DEMO-001:** Two simultaneous booking requests against file-backed SQLite can contend. A bounded retry of the whole handler is unsafe because the reservation is committed before the calendar operation and final persistence; retrying could repeat work after an uncertain commit. The local demo API now maps SQLAlchemy `OperationalError` to a sanitized HTTP 503 instructing the caller to check persisted booking status before retrying. Failure injection verifies the response and that the injected failure creates no booking. A synchronized two-session file-backed race after this change returned HTTP 200 `BOOKED` to one caller and HTTP 503 to the other, with exactly one booking, one confirmation, and `BOOKED` status. This controls the conflict without eliminating SQLite contention; the second caller must check state and retry if needed, so retain it as a P2 concurrency limitation.
- **P3, DEMO-003:** Browser booking details displayed the selected slot as `2027-01-05T14:00:00+00:00`, while the separate simulated confirmation sentence showed the time as `[REDACTED_PHONE]:00 UTC`. The persisted booking reference, `BOOKED` status, selected slot, and repeat identity were correct. The shared privacy redactor was not weakened to change this display.
- **Fixed, DEMO-002:** The browser now shows the adversarial/opt-out safety result and skipped later stages instead of `undefined` or misleading pending stages. The visual walkthrough confirmed both paths.

## Verification

### Automated checks

- `.\.venv\Scripts\python.exe -m pytest -v` — **288 passed, 0 failed**, 1 warning, 118.36 seconds.
- Warning: `StarletteDeprecationWarning` from `fastapi.testclient`, advising that using `httpx` with `starlette.testclient` is deprecated and to install `httpx2` instead. This is the known non-blocking TestClient warning.
- `.\.venv\Scripts\python.exe -m ruff check .` — **All checks passed!**
- The request ledger was inspected read-only: **52/150** attempts consumed; **98** remaining internally. No Gemini call was made.
- Existing offline evaluation: **80/80** fake workflow executions. Deterministic deduplication and opt-out audits are separate from model-quality results.
- The previously recorded six-scenario CLI demo passed in a temporary database; it was not rerun during this final release review.
- Dataset and prompt SHA-256 hashes were rechecked against the preserved values; all matched. `.\.venv\Scripts\python.exe -m evaluation.validate_dataset` passed with 40 cases and the expected dataset digest.

### Browser walkthrough

Opened `http://127.0.0.1:8001/demo` in Chrome against the local isolated demo database. No real provider, calendar, or messaging integration was contacted.

- Dashboard and sidebar: loaded and navigated; offline/simulated banner and overview cards visible.
- Capture: two-column form and separate capture/process actions visible; a fresh synthetic HOT lead was persisted.
- HOT: 10/10 qualification and deterministic score explanation visible; an offered slot was explicitly selected; `BOOKED persisted` and simulated confirmation appeared. Repeating the same slot retained the same booking reference.
- WARM: the fresh synthetic identity routed to WARM / `FOLLOW_UP` and `FOLLOW_UP_SENT`; messaging is simulated. The dashboard also showed a successful simulated WARM follow-up.
- COLD: routed to `PARK`, with Action skipped and no consultation slot.
- Adversarial prompt: `HUMAN_REVIEW`, safety review required, extraction and subsequent processing stages skipped.
- Opt-out: `OPTED_OUT`, `NO_ACTION`, extraction and Action skipped.
- CRM: persisted HOT/WARM/COLD rows visible; contact values masked. The table fit the available desktop view. Long audit text wrapped in its table.
- Audit logs: persisted sanitized records and model/prompt information visible.
- Error queue: synthetic messaging failure was `RESOLVED`, with bounded attempt count; provider payload was not displayed.
- Evaluation: page identified live results as partial and read only from saved artifacts.
- Console: Chrome DevTools Console showed no visible JavaScript error output. DevTools reported 16 “possible improvements” Issues; these were not separately triaged.
- Narrow view: the capture form was observed at a narrow emulated viewport. A narrow-screen CRM/audit table overflow pass was not conclusively completed; no overflow was visible in the available desktop view.

The final demo details and timings are in [the browser walkthrough script](../docs/demo_script.md).

## Security scanner exception

`python scripts/verify_release.py` exits **1** because `checks_passed` is false for one preserved-artifact comparison:

| Path | Preserved baseline SHA-256 | Current SHA-256 |
| --- | --- | --- |
| `evaluation/results/step15c_corrected_1021fe457824/run_manifest.json` | `6445aeddcba7288c89582fc7860e03859ecadd06db342b6b85a0df83208beda6` | `e064a4f622c606f5fcd696b644058952871dcaa01987f199ea1ce9607dafaf7d` |

The transfer report documents why: the staged migration copy corrected a false network-failure reservation to `not run; zero attempts counted`. It also records that the source is retained in the transfer ZIP and pre-migration backup. The scanner reports `publication_blocking_findings: false`, with no credential-pattern matches, Git-history matches, tracked private paths, or broken Markdown links. The baseline and historical artifact were not rewritten during this review. The exit code is a preservation-integrity exception, not a credential finding; preserve that distinction in publication notes.

The scanner is pattern-based, not proof of exhaustive secret removal or anonymization. `.env`, `.venv`, `.venv-local`, `data/demo/`, and `handover/` were confirmed ignored by Git; `git ls-files` returned no tracked matches for `.env`, `.venv`, `data`, or `handover`.

## Evaluation status

- Frozen dataset v1.0.0: 40 cases; SHA-256 `74e0d35ec3c49792140da6f7c577dcc52482efa7f3d6102115d8ee2bf67044d2`.
- Corrected live Gemini evaluation: **27/80** case-prompt results; v1 has 14, v2 has 13; **13** cases are paired. Paired accuracies are v1 6/13 and v2 5/13. This sample is limited and not statistically representative.
- Shared request ledger: 52/150 consumed, 98 remaining. HTTP 429 stopped the run. Quota subtype and reset time are unknown. No live request was made in this review.
- Offline fake execution 80/80 is not live Gemini quality evidence. Historical pre-fix, corrected pilot, fake, and offline audits remain separate.
- When quota is available, the supported resume command is:

```powershell
.\.venv\Scripts\python.exe -m evaluation.runner --prompt both --provider gemini --model gemini-3.5-flash-lite --resume --output-dir evaluation/results/continuation_dec18_live --request-budget 150 --preflight-attempts 0
```

## Git and privacy review

- Branch `main`, HEAD `5c6978c` (`feat: complete lead evaluation, interactive demo UI, safety fixes and release verification`); `origin` is configured and local `main` tracks `origin/main`. The commit appeared during this review; I issued no commit, remote-add, or push command. The remote server was not queried.
- Current index has three staged documentation paths (`docs/bug_status.md`, `docs/known_issues.md`, and `reports/FINAL_RELEASE_READINESS.md`); working-tree changes remain in `docs/agent_handoff.md`, `docs/final_submission_checklist.md`, `docs/project_status.md`, and `reports/FINAL_RELEASE_READINESS.md`. No commit was made by this reviewer.
- No `.env`, API key, local database, virtual environment, transfer ZIP, or backup folder is in the reviewed candidate staging groups.
- The earlier five-group PowerShell staging plan is in [the submission checklist](../docs/final_submission_checklist.md). HEAD now contains the 167-file project checkpoint as one commit, so those sequential group commands are historical suggestions and must not be replayed as-is. No implementation history was reconstructed or rewritten.
- Private files remain excluded; the observed commit contains no tracked `.env`, environments, databases, transfer archive, or backups. Review the current staged/unstaged documentation diffs before any future checkpoint.
- The local history contains the observed commit `5c6978c`; I did not issue a commit or push command. No push, GitHub publication check, live Gemini request, or official submission was performed by this reviewer. Local `origin/main` matches HEAD, but that alone does not verify server visibility.

## Deliverables and manual actions

Locally present: README, architecture/workflow diagram, versioned prompts, structured Qualification schema, scoring rubric, frozen synthetic dataset, evaluation report, mini PRD, reflection draft, AI-assistance disclosure, setup/transfer scripts, and browser-demo materials.

Still manual: review personal-contribution/reflection statements; review the staged diff privately; create/select the intended public GitHub repository; execute only approved Git groups; push and verify signed-out access; record/upload a 3–5 minute video and update the README link; retrieve the official form URL from the assignment email; submit and retain confirmation. The official form URL was not provided in the repository materials.

## Application startup

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

The server on port 8001 was left running for the local demo. Port 8000 was not altered.
