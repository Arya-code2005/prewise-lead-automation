# 09.5 Safety and failure handling

Status: Complete with documented phrase-detection limitations.
Files changed: `app/services/qualification_policy.py`, `app/services/qualification_workflow.py`, tests and `docs/qualification.md`.
Implementation: Opt-out stops LLM automation and sets OPTED_OUT; prompt-injection patterns, human requests, complaints, legal threats, abuse, and extracted sensitive categories require HANDED_OVER review. Extraction failure does not persist fabricated values.
Verification: Parametrized sensitive/opt-out and failure tests pass within 111 full-suite tests; Ruff passes. Tests verify protected statuses and status recheck after LLM.
Bugs/fixes: Added standalone STOP, direct human requests, broader legal threat matching, and human representative phrase detection; opt-out from CLOSED/HANDED_OVER transitions only to OPTED_OUT.
Risks/assumptions: Phrase rules are intentionally narrow; complete privacy/guardrails remain Step 13 work.
Blockers: None for Step 09.
Remaining: Broader language and adversarial safety evaluation is future work.
Next action: Do not expand safety scope outside Step 13.
