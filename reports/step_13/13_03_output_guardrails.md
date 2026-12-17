# 13.3 Output and communication guardrails

- **Implementation status:** Implemented; retrospective report.
- **Files changed:** `app/services/message_templates.py`, `app/services/action_orchestration.py`, template and workflow tests.
- **Functionality:** Versioned v1 builders remain the only internal message sources; execution validates supported kind/version and unsafe content. Personalization omits unsafe name/topic values, prices, discounts, guarantees, credential-like text, and internal scoring terms. Simulated slots and explicit selection remain enforced.
- **Verification:** Template safety, unsafe personalization, explicit-slot validation, booking replay, message cap, and opt-out checks are part of the 207-pass suite.
- **Bugs and fixes:** Added pre-reservation template/version/content validation; internal data is not accepted as arbitrary template instructions.
- **Assumptions:** Current deterministic v1 templates are approved local templates.
- **Limitations:** Integrations remain simulated; syntactic screening cannot prove every message semantically safe.
- **Contract changes:** No domain changes; internal template validation added.
- **Blockers:** None identified.
