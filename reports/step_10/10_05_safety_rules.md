# 10.5 — Safety and conservative scoring

**Status:** Implemented; targeted tests added. **Verification:** Full suite 139 passed, 0 failed; Ruff passed.

Scoring rejects opted-out, closed, handed-over, and awaiting-clarification leads. A qualification opt-out transitions an eligible lead to OPTED_OUT; sensitive categories and injection flags transition to HANDED_OVER without applying a score. Identity-conflict events are rejected by `score_event`. Missing values score zero, low confidence is returned and persisted as a review signal, and the service has no model or outbound-delivery dependency. Unit and SQLite integration tests cover these paths and absence of outbound actions.

**Risks/assumptions:** Safety decisions use existing qualification flags and statuses; confidence threshold 0.65 is proposed, not calibrated. **Bugs/blockers:** None found. **Next:** Step 11 must honor the review signal; comprehensive privacy guardrails remain in Step 13.
