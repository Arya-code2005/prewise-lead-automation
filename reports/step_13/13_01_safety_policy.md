# 13.1 Centralized safety policy

- **Implementation status:** Implemented; retrospective report.
- **Files changed:** `app/services/qualification_policy.py`, `app/services/safety_actions.py`, qualification/action workflows and tests.
- **Functionality:** Safety precedence retains opt-out first, deterministic pre-extraction checks, validated post-extraction signals, protected statuses, and atomic cancellation of pending/failed actions on opt-out.
- **Verification:** Website/Instagram opt-out, sensitive categories, identity conflicts, low confidence, BOOKED opt-out, and retry blocking are in the 207-pass suite.
- **Bugs and fixes:** Opt-out previously left retryable actions eligible; shared helper now skips them and resolves their queue retries while preserving successful booking rows.
- **Assumptions:** Existing 0.65 confidence threshold and three-message cap remain.
- **Limitations:** Phrase detection is heuristic and multilingual coverage is incomplete.
- **Contract changes:** No domain changes.
- **Blockers:** None identified.
