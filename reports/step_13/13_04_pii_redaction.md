# 13.4 PII redaction and secret protection

- **Implementation status:** Implemented; retrospective report.
- **Files changed:** New `app/security/redaction.py`; `app/repositories/supporting.py`; redaction tests and audit callers.
- **Functionality:** Recursive field-aware masking covers common email/phone values, names, handles, external identifiers, API keys, Google-style keys, authorization/Bearer, password/token/secret assignments, and sensitive URL query values. Scalar types and internal correlation UUIDs remain intact. CRM contact storage is unchanged.
- **Verification:** Synthetic nested data, stored audit copies, credential values, free-text PII, URL parameters, and ID preservation passed in the 207-test suite.
- **Bugs and fixes:** Existing narrow credential-only regex expanded to shared persistence-boundary redaction; phone-like masking initially changed numeric UUID fragments, so internal ID fields and audit correlation refs are explicitly preserved.
- **Assumptions:** Audit copies are sanitized at repository persistence boundaries.
- **Limitations:** Pattern redaction is not complete anonymization; new formats and custom fields may need rules.
- **Contract changes:** None.
- **Blockers:** None identified; `.env` and database ignore verification is recorded in final report.
