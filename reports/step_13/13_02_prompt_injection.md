# 13.2 Prompt-injection protection

- **Implementation status:** Implemented; retrospective report.
- **Files changed:** `app/services/qualification_policy.py`, `app/services/qualification_workflow.py`, `app/adapters/llm/clients.py`, provider/workflow tests.
- **Functionality:** Deterministic checks cover instructions to override rules, force HOT, reveal prompts/credentials, impersonate administrators, authorize discounts, and book without consent. User-controlled website/contact fields are checked. Gemini sends unchanged v1 prompt as `systemInstruction`, separate from untrusted user JSON. `Qualification` rejects extra fields.
- **Verification:** Six representative attacks, a website form-field attack, ordinary inquiry acceptance, request-body isolation, and extra-field rejection passed in the 207-test suite.
- **Bugs and fixes:** Prompt and lead data previously shared user-message role; request construction now separates them by system/user role.
- **Assumptions:** `qualification_v1` remains runtime default and its artifact is unchanged.
- **Limitations:** Detection is heuristic and cannot guarantee prompt-injection prevention; no live Gemini call was made.
- **Contract changes:** None.
- **Blockers:** None identified.
