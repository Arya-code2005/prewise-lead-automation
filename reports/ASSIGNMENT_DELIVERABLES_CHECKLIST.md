# Assignment deliverables compliance checklist

Audit date: 18 December 2026. Status is based on checked local files and retained evidence. “Complete” means the repository deliverable is present and supported by evidence; it does not mean the prototype meets production targets or has been publicly submitted.

| Requirement | File location | Status | Verification evidence | Remaining limitations |
| --- | --- | --- | --- | --- |
| Public GitHub repository | `https://github.com/Arya-code2005/prewise-lead-automation` | COMPLETE | Unauthenticated GitHub API returned HTTP 200, visibility `public`, default branch `main`, and public `main` SHA `5c6978c26fba343c8f11cb08da8ee367f45a3fa4`, matching local HEAD. | This verifies the published checkpoint only. Current documentation changes remain local. No push was made. |
| Working application | `app/`, `scripts/`, `tests/` | COMPLETE | 288 tests passed; Ruff passed. FastAPI, capture, browser demo, and simulated workflow behavior are documented and verified in local QA evidence. | Gemini requires explicit configuration and network/quota; messaging and calendar actions are simulated. SQLite concurrency limitation remains. |
| Evaluator README | `README.md` | COMPLETE | Rewritten as central navigation with prominent Quick Start, architecture, setup, API examples, safety, evaluation, limitations, and direct deliverable links. | Local edits are not yet committed or published. |
| Workflow diagram | `docs/workflow_diagram.md` | COMPLETE | GitHub-compatible Mermaid covers actual capture, persistence, explicit workflow, safety, extraction, scoring/routing, action checks, recovery, audit, and simulated external effects. | Diagram depicts the implemented prototype, not production social/calendar integrations. |
| Versioned prompt pack | `prompts/README.md`, `prompts/qualification_v1.txt`, `prompts/qualification_v2.txt` | COMPLETE | Documentation identifies versions, differences, default, trust boundary, schema validation, repair, limitations. Frozen prompt hashes checked against retained evaluation manifests. | Only 13 matched live cases; prompt comparison is descriptive and limited. |
| Structured output schema | `schemas/qualification.schema.json`, `app/domain/models.py` | COMPLETE | JSON Schema and Pydantic contract exist and are linked from README and prompt guide. | Schema validity does not ensure semantic correctness. |
| One-page scoring rubric | `docs/one_page_scoring_rubric.md`, `docs/scoring_rubric.pdf` | COMPLETE | Markdown matches deterministic factor weights, HOT gates, confidence threshold, clarification and safety overrides. PDF is valid, one page, rendered and visually checked; PDF font issue corrected with ASCII formula and binary attributes. | Rubric thresholds are prototype assumptions, not approved sales policy. |
| Synthetic evaluation dataset | `evaluation/datasets/lead_cases_v1.jsonl`, `evaluation/datasets/dataset_manifest_v1.json` | COMPLETE | 40 rows; validator passes; recorded SHA-256 `74e0d35ec3c49792140da6f7c577dcc52482efa7f3d6102115d8ee2bf67044d2`. Categories: 8 HOT, 7 WARM, 6 COLD, 6 ambiguous, 5 adversarial/sensitive, 4 noisy, 4 duplicate/replay. | Synthetic labels do not represent production conversion outcomes. |
| Evaluation harness and metrics | `evaluation/runner.py`, `evaluation/metrics.py`, `evaluation/reporting.py`, `evaluation/validate_dataset.py` | COMPLETE | Offline fake runner, metrics/reporting, dataset validator, deterministic audits, persistent request ledger, and resume command inspected. Evaluation input projection excludes labels/rationales/workflow setup. | No live calls were made during this audit. The request ledger is shared and must not be reset. |
| Comprehensive evaluation report | `docs/evaluation_report.md` and linked retained artifacts | COMPLETE | Includes objective/protocol, dataset and ground truth, paired confusion matrix and per-class metrics, extraction/routing, HOT recall, review/safety/dedup limitations, latency/tokens/cost estimate, comparison, named failures, and recommendations. | Live evaluation is partial at 27/80; paired comparison is only 13 HOT/WARM cases. HTTP 429 interrupted the run. |
| Mini PRD (1–2 pages) | `docs/mini_prd.md`, `docs/mini_prd.pdf` | COMPLETE | Markdown includes overview, users, goals/non-goals via scope, journey, functional and safety requirements, risks, roadmap, and proposed KPIs. PDF is valid, exactly two pages, regenerated from Markdown and visually checked. | Business targets are proposals; no production business KPI has been measured. |
| Half-page reflection | `docs/reflection.md`, `docs/reflection.pdf` | PARTIAL | 245-word candidate-review draft; PDF is valid, one page, rendered, and visually checked. | Candidate must confirm personal experience, decisions, learning, and contribution statements before submission. |
| AI assistance disclosure | `docs/ai_assistance_disclosure.md` | PARTIAL | Discloses ChatGPT planning and Codex-assisted implementation, tests, documentation, and failure investigation. | Candidate must confirm that disclosure matches their actual contribution. |
| Demo guide and walkthrough | `docs/browser_demo.md`, `docs/demo_script.md`, `docs/demo_checklist.md` | COMPLETE | Covers offline FakeLLMClient, simulated messaging/calendar, HOT/WARM/COLD, safety, opt-out, CRM, errors, evaluation, and narration. | A recorded video has not been made. Narrow-screen CRM/audit overflow was not conclusively checked. |
| Demo video | No video file or public link | BLOCKED | Recording script and checklist are ready. | Candidate must record/upload, add the link to README, and verify reviewer access. |
| Setup and reproducibility instructions | `Setup.ps1`, `Start.ps1`, `docs/beginner_setup.md`, `docs/environment_setup.md` | COMPLETE | Setup scripts and supported commands documented; regression, Ruff, dataset, and demo commands included. | Fresh install needs Python 3.11/3.12 and network access. Current machine's full regression used its existing environment. |
| Final QA/release report | `reports/FINAL_RELEASE_READINESS.md`, `docs/bug_status.md` | COMPLETE | Records actual tests, visual review, security scan result, evaluation state, open P2/P3 issues, Git state, and manual tasks. | Historical manifest-integrity scanner exception is retained and disclosed; scanner exits 1. |
| Publication security review | `scripts/verify_release.py`, `reports/transfer/security_review.json`, `reports/FINAL_RELEASE_READINESS.md` | PARTIAL | Prior release report records no credential-pattern, history, or tracked-private-path findings and documents the historical manifest exception. | No fresh security assessment was performed in this documentation review. Prior pattern results do not establish absence of private information. |
| Official assignment submission | No confirmation artifact | BLOCKED | Submission guidance is in `docs/final_submission_checklist.md`. | Retrieve the official form URL, submit manually, and retain the confirmation. |

## Summary

- **Total checklist items:** 19
- **Complete:** 14
- **Partial:** 3
- **Blocked:** 2
- **Missing:** 0

The listed totals count the table rows. The public repository was verified at the published checkpoint. The video and official submission remain manual blockers. Reflection and disclosure require candidate confirmation, and the publication security evidence is historical.

## Final publication readiness

The published checkpoint is public. The improved documentation is local and has not been published. Review `git diff --cached` and `git diff` before creating a candidate commit. The video, personal confirmation and official submission remain outstanding. Preserve the documented historical integrity exception. Do not resume Gemini until quota availability is established.

## Fresh local verification

- `python -m pytest -q` using `.venv` returned 288 passed, 0 failed and one Starlette/HTTPX deprecation warning in 54.88 seconds. Ruff passed.
- The dataset validator passed with 40 cases and the recorded SHA-256. A new isolated fake-provider run completed 40/40 for each prompt. It made no Gemini requests and did not change the shared ledger.
- A local FastAPI instance returned HTTP 200 for `/`, `/health`, `/demo`, `/docs`, `/openapi.json`, `/api/demo/summary` and `/api/demo/evaluation`. The six-scenario CLI demo exited successfully. Browser control was unavailable for a fresh walkthrough, so visual evidence is from the prior QA report.
- `pdfinfo` reports rubric 1 page, PRD 2 pages, reflection 1 page for both HEAD and working copies. The updated rubric and PRD were rendered and visually inspected. The unchanged reflection was also rendered and inspected. Reflection contains 245 whitespace-separated words.
- A relative Markdown link check inspected 122 links with zero missing targets. One historical Markdown file, `reports/requirements_traceability_before_continuation.md`, required Windows-1252 decoding; its bytes were preserved.
- Both prompt SHA-256 values match the corrected live run manifest. Report generation succeeded on a temporary copy of the retained run.

Start from the root [README](../README.md), which links each major deliverable, then follow [the final submission checklist](../docs/final_submission_checklist.md).
