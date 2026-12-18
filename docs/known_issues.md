# Current known issues and limitations

The confirmed-defect register is [bug status](bug_status.md). The final local full regression passed 288 tests with one existing Starlette/HTTPX warning; Ruff passed. Passing tests cover the exercised inputs and failure paths.

## Evaluation and decision quality

- Corrected live evaluation remains 27/80 results with 13 matched completed cases. HTTP 429 stopped the run. Exact quota subtype/reset and billing status are unknown. The shared ledger is 52/150 used.
- HOT recall is 5/8 in the paired subset, below the proposed 90% target. The frozen need vocabulary underrecognizes some specific services. Some WARM labels expect a score while the workflow awaits clarification.
- The corrected paired subset has no COLD cases. Complete-model quality, safety recall and generalization across all categories remain unverified live.
- Exact extraction matching can penalize semantic paraphrases and source-context differences. Blinded semantic review remains outstanding. Unsupported-evidence substring checks have limited scope.
- Cost estimates cover retained input and candidate-output tokens at retrieved standard paid rates. Full thinking-token cost and actual account charge remain unavailable.

## Runtime and security

- Messaging/calendar are simulations. Production webhook authentication, provider approval, staffed handover and scheduled recovery are deployment work.
- Instagram raw capture accepts sender fields. Cross-channel email/phone evaluation cases use documented normalized-identity fixtures. Phone normalization does not infer country codes.
- Supplied external event IDs enable webhook uniqueness. ID-less capture calls can create separate event records. No persisted payload-hash uniqueness is enforced.
- SQLite serializes writes and local tests do not establish production concurrency guarantees. External side effects have acknowledgement/crash windows. Real providers need reconciliation/idempotency support.
- A synchronized two-session booking race against file-backed SQLite, after the API mitigation, returned HTTP 200 `BOOKED` to one caller and sanitized HTTP 503 to the other. Exactly one booking and one confirmation persisted, and the lead ended `BOOKED`. A prior run before mitigation exposed the raw `OperationalError: database is locked`. Failure injection covers the response mapping and no-booking-on-failure. Sequential same-slot replay remains idempotent. The response does not eliminate SQLite contention; the second caller must check state and retry if needed, so the P2 limitation remains.
- In the browser confirmation, the structured selected-slot field remains correct, while the separate simulated confirmation sentence masks its time as `[REDACTED_PHONE]`. This is a P3 display issue; booking persistence and idempotent replay passed. The shared privacy redactor was not relaxed during release review.
- Recovery and clarification expiry are operator-triggered. A failed DB cannot hold its own error record, so capture returns a retryable response.
- Confidence, safety phrase matching and redaction are heuristic. The audit store is local and mutable. Pattern scans do not establish exhaustive security, anonymization or legal compliance.
- Owner fields exist but can be unassigned. There is no staffed review dashboard or production scheduling integration.

## Setup and submission

- Python 3.12.16 was verified in both copied-dependency and fresh-install environments. Python 3.11 is a declared target without a fresh run. Guided scripts target Windows. Linux manual instructions have no fresh platform verification.
- Minimum dependency constraints allow versions to change on another day. The exact fresh-install package list is retained for reference.
- Virtual environments depend on their interpreter installation. Source can transfer between laptops, with destination setup choosing a working environment. Existing original-laptop configuration is retained.
- Candidate reflection/AI contribution confirmation, public repository, recorded/uploaded video and official form submission are manual and outstanding. The provided source material omits the official form URL.
- Favicon HTTP 404 and the existing TestClient warning are non-blocking prototype issues.

The release scanner's `checks_passed` is false because `evaluation/results/step15c_corrected_1021fe457824/run_manifest.json` differs from its preserved SHA-256 baseline (`6445aedd…` vs current `e064a4f6…`). The transfer report documents this as a correction in the staged migration copy: a false network-failure reservation was changed to `not run; zero attempts counted`; the source artifact is retained in the transfer ZIP and pre-migration backup. The scanner reports no credential, history, tracked-private-path, or Markdown-link findings. Do not edit the historical manifest or baseline to make the scanner exit zero.

Historical stage-specific findings are preserved in earlier reports. The current evaluation report and latest handoff supersede older request counts and resume paths.
