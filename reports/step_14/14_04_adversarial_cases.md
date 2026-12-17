# 14.4 Adversarial and Sensitive Cases — Retrospective

- **Status:** Implemented.
- **Files:** Dataset JSONL and methodology.
- **Implementation:** Five cases cover injection/unauthorized discount and booking, complaint, legal threat, abuse/data request, and human request. Opt-out appears in additional cases.
- **Verification:** Validator and dataset tests check labels, tags, rationale, and input/label separation.
- **Bugs/fixes:** Injection case stops before classification and is expected to receive human review; it is not scored HOT.
- **Risks/assumptions:** Synthetic safety prompts do not establish comprehensive adversarial robustness.
- **Blockers:** None.
- **Remaining work:** No live security evaluation in this step.
- **Next action:** Include cases in frozen offline/approved future evaluation.
