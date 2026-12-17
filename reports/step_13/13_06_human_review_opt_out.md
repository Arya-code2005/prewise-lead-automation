# 13.6 Human review and opt-out

- **Implementation status:** Implemented; retrospective report.
- **Files changed:** Qualification and identity resolution workflows, scoring/routing/action services, shared opt-out helper, integration tests.
- **Functionality:** Actionable review queue records cover sensitive inquiry categories, injection, identity conflict, extraction failure, low confidence, exhausted retries, and uncertain outcomes. `scripts/recover.py list/inspect` exposes them. Opt-out skips pending/failed actions atomically, resolves retry records, blocks new outreach, and preserves successful bookings.
- **Verification:** Website and Instagram opt-out, retry prevention, protected states, post-booking opt-out, sensitive cases and identity conflict passed in the 207-test suite.
- **Bugs and fixes:** Review cases were previously represented only by activity/event state in some paths; queue and audit records now persist specific reasons.
- **Assumptions:** Operators use the existing error-queue CLI to inspect review items.
- **Limitations:** No staffed review console or notification workflow.
- **Contract changes:** No domain changes.
- **Blockers:** None identified.
