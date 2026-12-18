# Final submission checklist

## Deliverable status

| Deliverable | Status | Evidence / action |
| --- | --- | --- |
| Public GitHub repository | Manual | No remote is configured and nothing has been published. Create/select the repository and push only reviewed commits. |
| README | Ready locally | `README.md` contains project and setup information; review its final links before publication. |
| Architecture diagram | Ready locally | `docs/architecture.md` and `docs/workflow_diagram.md` contain the workflow diagram. |
| Versioned prompts | Ready locally | `prompts/qualification_v1.txt` and `prompts/qualification_v2.txt`; v1 remains default. |
| Structured output schema | Ready locally | `schemas/qualification.schema.json`. |
| Scoring rubric | Ready locally | `docs/scoring_rubric.md`, `docs/one_page_scoring_rubric.md`, and PDF copy. |
| Synthetic evaluation dataset | Ready locally | Version 1.0.0, 40 cases; SHA-256 `74e0d35ec3c49792140da6f7c577dcc52482efa7f3d6102115d8ee2bf67044d2`. |
| Evaluation report | Ready with limitation | Offline fake run 80/80; live Gemini evaluation 27/80; paired comparison 13 cases; HTTP 429 stopped continuation. Do not present this as complete live validation. |
| Mini PRD | Ready locally | `docs/mini_prd.md` and PDF. |
| Reflection | Draft ready for candidate review | `docs/reflection.md` and PDF exist. Confirm every personal-contribution statement before publication. |
| AI assistance disclosure | Ready locally; candidate review | `docs/ai_assistance_disclosure.md`; confirm that it accurately describes the candidate's use. |
| Demo video | Manual | Record and upload the walkthrough in `docs/demo_script.md`, then replace the README's pending video link and verify reviewer access. |
| Official submission | Manual | The original assignment form URL was not present in supplied materials. Retrieve it from the assignment email, submit, and retain the confirmation. |

## Local release checks

- Final full suite after booking-error handling: `.\.venv\Scripts\python.exe -m pytest -v` — 288 passed, 0 failed, one existing Starlette/HTTPX TestClient deprecation warning, 118.36 seconds. Ruff passed.
- Ruff: `.\.venv\Scripts\python.exe -m ruff check .` passed.
- No confirmed P0/P1 defect. Open P2: simultaneous file-backed SQLite booking may hit a lock. The demo API returns sanitized HTTP 503 on SQLAlchemy operational errors with a check-status-before-retry instruction; it does not guarantee the contending request succeeds. Sequential booking replay remains idempotent. See `docs/bug_status.md`.
- Open P3 display issue: the booking detail shows its selected UTC time correctly while the separate simulated confirmation sentence masks the time as `[REDACTED_PHONE]`.
- The release scanner exited 1 only for the documented historical manifest hash difference; it reported no credential patterns, history matches, tracked private paths, or broken local links. Do not change the preserved baseline or historical manifest to silence the result.
- `main` at `efb1e04`, no remote, no staged paths, uncommitted work present. No commit or push is part of this checklist.
- `.env`, `.venv`, `.venv-local`, `data/demo/`, and `handover/` are ignored. Keep secrets, databases, environments, caches, transfer archives, and backup folders out of staging.

## Candidate Git plan

These five groups are a proposed organization of the **current uncommitted tree**, not a claim about historical implementation order. Run from `E:\Lead_Automation`; inspect each staged diff before making that candidate commit. Do not stage all files with `git add -A`.

### Commit 1 — Opt-out correction and evaluation framework

```powershell
git add -- app/services/qualification_policy.py evaluation/runner.py evaluation/metrics.py evaluation/reporting.py evaluation/offline_dedup_audit.py evaluation/offline_optout_audit.py tests/integration/test_automation_workflow.py tests/integration/test_guardrails_privacy.py tests/unit/test_evaluation_runner.py reports/step_13b
git diff --cached --check
git diff --cached
git commit -m "fix: enforce opt-out and add evaluation safeguards"
```

### Commit 2 — Evaluation evidence and documentation

```powershell
git add -- evaluation/results docs/evaluation_report.md prompts/README.md reports/continuation_baseline_hashes.json reports/step_15 reports/step_16/05_evaluation_report.md
git diff --cached --check
git diff --cached
git commit -m "docs: preserve evaluation evidence and limitations"
```

### Commit 3 — Setup scripts and laptop migration tooling

```powershell
git add -- .gitignore .gitattributes Setup.ps1 Start.ps1 Update-LeadAutomation.ps1 scripts/package_handover.py tests/integration/test_transfer_updater.py docs/beginner_setup.md docs/return_to_original_laptop.md reports/step_17 reports/transfer/LAPTOP_TRANSFER_REPORT.md reports/transfer/preliminary_release_review.json reports/transfer/security_review.json
git diff --cached --check
git diff --cached
git commit -m "build: add guarded setup and laptop transfer tools"
```

### Commit 4 — Interactive demonstration UI

```powershell
git add -- app/main.py app/demo_ui.py app/static/demo.html scripts/demo.py tests/conftest.py tests/fixtures/demo_leads.json tests/integration/test_browser_demo.py tests/integration/test_demo_cli.py docs/browser_demo.md docs/demo_guide.md docs/demo_checklist.md reports/step_18/BROWSER_DEMO_UI_REPORT.md
git diff --cached --check
git diff --cached
git commit -m "feat: add isolated interactive lead workflow demo"
```

### Commit 5 — Final QA fixes and verification reports

```powershell
git add -- AGENTS.md README.md docs/agent_handoff.md docs/architecture.md docs/decisions.md docs/environment_setup.md docs/guardrails_and_privacy.md docs/known_issues.md docs/project_status.md docs/requirements_traceability.md docs/bug_status.md docs/ai_assistance_disclosure.md docs/final_submission_checklist.md docs/demo_script.md docs/interview_walkthrough.md docs/mini_prd.md docs/mini_prd.pdf docs/one_page_scoring_rubric.md docs/reflection.md docs/reflection.pdf docs/scoring_rubric.pdf docs/workflow_diagram.md reports/FINAL_RELEASE_READINESS.md reports/PROJECT_FINAL_REPORT.md reports/CONTINUATION_INSPECTION.md reports/PAUSED_HANDOFF_DEC18.md reports/agent_handoff_before_continuation.md reports/project_status_before_continuation.md reports/requirements_traceability_before_continuation.md reports/changed_files.txt reports/qa_audit reports/step_16/01_readme.md reports/step_16/02_workflow_diagram.md reports/step_16/03_prompt_pack.md reports/step_16/04_scoring_rubric.md reports/step_16/06_mini_prd.md reports/step_16/07_reflection.md reports/step_16/08_traceability.md reports/step_16/document_page_checks.json reports/step_16/STEP_16_FINAL_REPORT.md reports/step_18/01_assignment_checklist.md reports/step_18/02_repository.md reports/step_18/03_video.md reports/step_18/04_interview.md reports/step_18/05_submission.md reports/step_18/06_handoff.md reports/step_18/STEP_18_FINAL_REPORT.md reports/step_18/TRANSFER_UPDATER_REPORT.md reports/step_18/transfer_verification.json reports/step_18/transfer_zip_smoke.json scripts/verify_release.py
git diff --cached --check
git diff --cached
git commit -m "docs: finalize release readiness and submission review"
```

After reviewing the five commits locally, create the intended repository under the candidate's account. No remote is currently configured. Replace `<YOUR_REPOSITORY_URL>` only with the chosen repository URL:

```powershell
git remote -v
git remote add origin <YOUR_REPOSITORY_URL>
git push -u origin main
```

Set the intended visibility in GitHub, then verify the README, relative links and public access in a signed-out browser. Record/upload the video, update its README link, retrieve the official form URL from the assignment email, submit, and retain the confirmation. These publication and submission actions are still manual.
