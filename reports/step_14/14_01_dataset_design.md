# 14.1 Dataset Design — Retrospective

- **Status:** Implemented; 40 cases authored.
- **Files:** JSONL dataset, schema, manifest, README.
- **Implementation:** 36 independent inquiries followed by four multi-event workflow cases; required category counts encoded in manifest.
- **Verification:** Offline validator reports 40 records; hash recorded in manifest.
- **Bugs/fixes:** Exact replay authoring was constrained to a repeated website event; Instagram contact limitations are disclosed.
- **Risks/assumptions:** Synthetic scenarios and documented service categories only; fixture identities do not imply production capture behavior.
- **Blockers:** None for dataset creation.
- **Remaining work:** Full suite/Ruff and tracking closure.
- **Next action:** Run regression and static validation.
