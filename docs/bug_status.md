# Known defects and quality issues

This register records verified findings from the supplied history and this continuation. A passing suite establishes the tested cases and cannot count unobserved defects.

| ID | Finding | State and evidence |
| --- | --- | --- |
| BUG-001 | Explicit opt-out was missed when STOP ended a longer inquiry, and some contact-stop phrases were absent. | Fixed before this continuation in Step 13B. Independent positive/negative tests and the fresh 4/4 offline safety audit pass. |
| BUG-002 | The full evaluation harness crashed on the no-response timeout branch because generated event metadata lacked safety-reporting fields. | Fixed in this continuation. Full fake execution completes 80/80 and the full-dataset regression passes. |
| SETUP-001 | A copied Windows virtual environment points to another laptop's interpreter. | Addressed through a local environment and guided setup. The original environment is retained, with return-transfer instructions. |
| SETUP-002 | Git can convert line endings on another checkout and invalidate byte-hashed evaluation inputs/revisions. | Addressed with scoped `.gitattributes` rules that preserve bytes. Existing content and hashes are unchanged. |
| QUALITY-001 | Some commercially strong leads become WARM because the frozen need vocabulary awards two points and HOT requires three. | Open quality limitation. Both live variants recalled 5/8 HOT cases. Frozen evaluation rules remain unchanged. |
| QUALITY-002 | Some labels expect a class while the workflow is awaiting clarification. | Open workflow/evaluation timing mismatch. Missing predictions remain in accuracy denominators. No-response expiry is available and covered offline. |
| EXTERNAL-001 | Gemini returned HTTP 429 during the paired run. | External blocker. Corrected live coverage remains 27/80 and the shared budget remains 52/150 used. |
| DEMO-001 | Parallel booking requests against file-backed SQLite can hit `OperationalError: database is locked` for one caller. | Open P2 concurrency limitation. The browser demo now maps SQLAlchemy operational errors to a sanitized HTTP 503 advising a status check before retry. Deterministic failure injection verifies this response and no booking from the injected failure. The prior simultaneous reproduction left one persisted booking, one confirmation and a BOOKED lead; sequential same-slot replay is idempotent. The API mapping contains the exception but does not eliminate contention or guarantee success for both requests. |
| DEMO-002 | Safety-terminated records had blank qualification fields rendered as `undefined`, while normalization and later skipped stages were mislabeled as pending. | Fixed in `app/static/demo.html`; activity/event statuses now show normalization/safety completion and mark extraction, completeness, scoring and action as skipped. Static regression and final browser walkthrough confirmed the adversarial and opt-out views. |
| DEMO-003 | The booking detail shows the selected UTC slot correctly, but the separate simulated confirmation text redacts its time as `[REDACTED_PHONE]`. | Open P3 display limitation observed during browser walkthrough. The persisted booking reference, selected slot, BOOKED status and idempotent replay are correct. No change was made to the shared privacy redactor during release review. |

Five documentation links were identified during the first release scan. Three targeted missing final deliverables, and two were relative links in relocated historical copies. All five are resolved, and the final local-link check passes.

The historical count of two refers to BUG-001 and BUG-002 only. DEMO-002 is a separate presentation defect fixed during the final QA audit. DEMO-001 remains open as a P2 SQLite concurrency limitation with a sanitized API failure response. Temporary implementation/test mistakes corrected before completion are not counted as project defects.
