# 14.5 Duplicate and Replay Cases — Retrospective

- **Status:** Implemented.
- **Files:** Dataset JSONL, authoring file, methodology.
- **Implementation:** DUP-01 exact same-source/event replay; DUP-02 synthetic cross-channel normalized email; DUP-03 explicit E.164 phone; DUP-04 conflicting identities and conservative review.
- **Verification:** Validator checks references, event ordering and replay action expectations.
- **Bugs/fixes:** Cross-channel identity observations are explicitly workflow fixtures because Instagram capture has no email/phone fields.
- **Risks/assumptions:** Workflow scenarios are four cases, not independent classification observations; fixtures do not represent actual provider payload capability.
- **Blockers:** None for authored scenarios.
- **Remaining work:** Future integration harness must map fixtures to supported layers.
- **Next action:** Keep workflow outcomes separate from classifier metrics.
