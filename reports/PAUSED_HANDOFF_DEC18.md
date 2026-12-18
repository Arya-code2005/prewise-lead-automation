# Paused project handoff, 18 December 2026

## Goal, authorization and pause

Prewise Digital AI Engineer take-home assignment. The product captures, qualifies, stores, scores and acts on synthetic website and Instagram-style leads. The user authorized completion from Step 15C through Step 18, preserving existing work, with no commits, publication or submission. The user subsequently paused execution. This file is a progress summary for discussion with another GPT. Implementation remains paused.

The email states EOD 18 December 2026 and 48 hours from receipt. Earlier supplied planning records receipt around 16 December at 18:29 IST and proposes 18 December at 18:29 IST as a conservative cutoff. That receipt time has not been independently verified from the original email.

## Locations and portability

- Current checkout is `F:\lead automation`.
- Original laptop root is `E:\Lead_Automation`.
- Branch is `main`, last committed checkpoint `efb1e04`. All continuation changes are uncommitted, alongside preserved pre-existing changes.
- Original `.venv` is retained. Its launcher refers to Python 3.12.10 under `C:\Users\Asus` and cannot launch here.
- Ignored `.venv-local` uses bundled Python 3.12.16 and the transferred dependency packages via relative `.pth` entries. This environment was used for local verification.
- A separate fresh environment at `data/demo/install_verification` successfully installed the editable project and all declared development dependencies from scratch. Tests have not yet run in that fresh environment. Its FastAPI/Ruff and some transitive versions differ from the transferred packages because dependencies use minimum version constraints.
- `docs/return_to_original_laptop.md` describes the return transfer and original commands. Project commands use repository-relative paths. Original `.venv/pyvenv.cfg` and private `.env` were not rewritten.

## Existing baseline supplied by the candidate

Steps 01–14 and Step 13B were implemented before this continuation. They include FastAPI capture, Pydantic contracts, SQLAlchemy/SQLite CRM, identity resolution, webhook/action idempotency, Gemini and fake adapters, qualification/clarification, deterministic scoring, safety routing, simulated follow-up and explicit-selection booking, bounded retries, operator recovery, masked audit and a frozen synthetic dataset.

The model extracts facts. Python controls scores, confidence, state transitions and actions. External messages and calendar effects remain simulated. Capture HTTP endpoints persist and resolve events, with full workflow execution requiring an explicit service/CLI trigger.

## Step 15C results from this continuation

Frozen dataset and prompts are unchanged. Dataset SHA-256 is `74e0d35ec3c49792140da6f7c577dcc52482efa7f3d6102115d8ee2bf67044d2`. Production workflow revision remains `1021fe45782411f32890894024cef39e5d7b0e190f1ef76b8fa3beb0a23174ce`.

The sandbox could not resolve Google's endpoint. A credential-free public endpoint check succeeded outside the sandbox, followed by one successful ledger-counted Gemini pilot. Both prompts then ran sequentially on matching cases, with isolated databases and one attempt per extraction. The run stopped at the first HTTP 429. No later live request was sent.

| Evidence | Current result |
| --- | --- |
| Model | `gemini-3.5-flash-lite` |
| Corrected v1 | 14 completed, 0 incomplete, 26 unattempted |
| Corrected v2 | 13 completed, 1 incomplete, 26 unattempted |
| Corrected total | 27/80 completed case–prompt results, 33.75% |
| Matched completed subset | 13/40 cases, HOT-01..08 and WARM-01..05 |
| Paired classification accuracy | v1 6/13, v2 5/13 |
| Paired HOT recall | Both 5/8, 62.5% |
| Paired routing | v1 9/13, v2 10/13 |
| Shared ledger | 52/150 attempts used, 98 internal attempts remaining |
| Provider blocker | HTTP 429, no returned retry delay, exact quota subtype/reset unknown |

Historical pre-fix evidence still has 19/80 completed results with two matched completed cases. The earlier corrected Step 15C pilot still has zero completed results. Those runs remain separate from the new corrected run and cannot be added together as coverage of one experiment. The default remains `qualification_v1`.

New evidence is in `evaluation/results/continuation_dec18_live/`, including JSONL, metrics, paired comparison, manifest, generated report and cost assumptions. The persistent shared ledger is `evaluation/results/request_ledger.json`.

## Offline evaluation and fix

- Both prompt tags completed all 40 scenarios using the default empty FakeLLMClient, giving 80 offline workflow executions and zero live calls. This verifies harness execution and deterministic paths, with no model-quality claim. Evidence is under `evaluation/results/continuation_dec18_fake/`.
- Fresh deterministic duplicate/replay audit passed 4/4. Fresh opt-out audit passed 4/4 with no extraction calls. Evidence is under `evaluation/results/continuation_dec18_offline/`. DUP-02/03 still use documented evaluation-only normalized identity fixtures.
- The full offline run exposed a KeyError in `evaluation/runner.py` on AMB-05. The evaluator-generated no-response timeout event lacked safety-reporting keys. The fix supplies explicit false/null fields. A new full-dataset regression covers the path. Production workflow files, prompts, labels and scoring rules were preserved.
- Replaying saved extraction through the unchanged scorer identifies the three HOT misses as failed need-specificity gates. The frozen vocabulary gives 2/3 need points to those descriptions, despite raw totals of eight or nine. Several WARM labels expect a class while the workflow is awaiting clarification. Missing predictions remain in metric denominators.

## Step 16 documents drafted

- Rewritten `README.md` with setup, architecture, providers, actual API/CLI boundaries, demos, recovery, evaluation and limitations.
- `docs/workflow_diagram.md`
- `prompts/README.md`
- `docs/one_page_scoring_rubric.md`, alongside the preserved detailed rubric
- `docs/mini_prd.md`
- `docs/reflection.md`, with candidate-confirmation notes
- `docs/ai_assistance_disclosure.md`
- Updated `docs/evaluation_report.md`, including current paired metrics, confusion matrix, per-class metrics, latency, observed failures, partial coverage and historical evidence.
- `docs/return_to_original_laptop.md`

Google's official pricing page was checked on 18 December. The standard paid equivalent is USD 0.30 per million input tokens and USD 2.50 per million output tokens. `cost_estimate.json` estimates only the retained input/candidate-output token component, approximately USD 0.000867 per completed v1 scenario and USD 0.000962 for v2. Actual billing and full thinking-token cost remain unavailable. Historical metrics were not altered to add estimates.

## Step 17 work and actual verification

- Fresh baseline full regression passed 257 tests with one existing Starlette/HTTPX TestClient warning. Baseline Ruff and dataset validator passed.
- After the evaluator fix, `pytest -q tests/unit/test_evaluation_runner.py` passed 14 tests.
- New `scripts/demo.py` and `tests/fixtures/demo_leads.json` demonstrate HOT, WARM, COLD, adversarial, opt-out, recovery and replay using actual persisted workflow state. Scores and routes come from application code.
- `pytest -q tests/integration/test_demo_cli.py` passed one integration test covering all scenarios, explicit booking and repeated selection. The HOT invitation leaves the lead SCORED, and explicit slot selection produces BOOKED with three successful actions. An initial test incorrectly expected FOLLOW_UP_SENT for the HOT invitation and was corrected to the existing contract.
- Targeted Ruff on the demo, demo test, runner and evaluation tests passed.
- `tests/conftest.py` now blocks external socket connections in ordinary pytest processes, allowing loopback. The full suite has not yet been rerun with this guard and the new tests. Subprocess tests still require their explicitly fake/offline entry points.
- `reports/step_17/demo_verification.json` contains the persisted demonstration snapshot. Booking replay was verified in isolated test databases.
- Fresh dependency installation succeeded in the separate ignored environment. Runtime, API and test verification in that environment remain pending.

No final full-suite count is available after all changes. The new tests do not establish a fully rerun total of 259.

## Remaining work through Step 18

1. Review new drafts and code, run final full pytest and Ruff, and fix genuine regressions. Verify startup/API behavior, recovery, schema/dataset integrity and documentation commands. Run tests or smoke checks in the freshly installed environment and a clean source directory where practical.
2. Check public-ready files and Git history for credentials without printing secret values. Verify private configuration and generated databases are ignored. Final security review has not been completed.
3. Check Markdown links. README currently references missing `docs/interview_walkthrough.md`, `docs/final_submission_checklist.md` and `reports/PROJECT_FINAL_REPORT.md`. Create those deliverables. Check remaining referenced paths before calling documentation complete.
4. Finish the requirements traceability update, per-subtask Step 16/17/18 reports, final project report, decisions, issues, status tracker and latest handoff. Those tracking files still contain older checkpoint text. `AGENTS.md` has been updated with the user's Step 15C–18 authorization. Historical copies are under `reports/`.
5. Review `docs/demo_guide.md`, `docs/demo_script.md` and `docs/demo_checklist.md`; rehearse the exact commands on the original laptop. Confirm approximate PRD/rubric/reflection page lengths and candidate-specific reflection statements.
6. Prepare reviewed staging/Git commands and publication instructions for candidate use. The user prohibited automatic commits, publication and submission.
7. Candidate actions remain video recording/upload, reflection approval, repository publication/link verification and official form submission. No video, public repository or submission was produced by this continuation.
8. The full paired live evaluation is still partial. Provider quota can be revisited after availability is established, within the existing 98-attempt remainder and the same shared ledger. Offline deliverables can be completed while retaining this limitation.

## Handy resume commands for later review

These commands are references. Work remains paused.

```powershell
# Original laptop, from E:\Lead_Automation
$Python = '.\.venv\Scripts\python.exe'
# This laptop's existing verification environment instead uses .venv-local
& $Python -m pytest -q
& $Python -m ruff check .
& $Python evaluation\validate_dataset.py
& $Python -m scripts.demo --scenario all

# Explicit live resume only after provider availability is checked
& $Python -m evaluation.runner --prompt both --provider gemini --model gemini-3.5-flash-lite --resume --output-dir evaluation/results/continuation_dec18_live --request-budget 150 --preflight-attempts 0
```

## Gmail and external actions

A read-only Gmail search was initiated solely to find the official submission link missing from the pasted assignment email. The user saw a connection request. No Gmail result was obtained, and no email was sent. Gmail connection is optional for project completion. The official form URL remains unavailable in the supplied project context.

No commits, pushes, publication, application submission, paid-service activation, real customer messages or real calendar bookings were performed. Work remains paused after this summary.
