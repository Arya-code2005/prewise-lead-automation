# Step 16.05 - Measured evaluation report

Status is COMPLETE DOCUMENTATION / PARTIAL LIVE EVIDENCE. This report was consolidated after the actual verification, with no independent per-document test run implied.

## Objective and completed work

Paired and all-attempt denominators, confusion matrices, latency, cost component and observed failures are disclosed. Live evaluation remains partial.

## Files and evidence

docs/evaluation_report.md, evaluation/results/continuation_dec18_live

## Verification

Shared final commands were .venv-local/Scripts/python.exe -m pytest -q, the fresh-install interpreter -m pytest -q, -m ruff check ., and evaluation/validate_dataset.py. Both full suites passed 259 tests with zero failures and one existing warning. Runtime/API/demo and page checks are recorded in the corresponding JSON artifacts.

Documentation-only acceptance uses content review, links and executed documented entry points. Security results are limited to the scan and provenance methods described in the final report.

## Blockers, bugs and limits

Live Gemini evaluation remains 27/80 after HTTP 429. The shared ledger is 52/150 used. Candidate personal review, video recording/upload, Git publication and submission remain manual. Frozen prompts, scoring rules and labels were preserved.

## Decisions, contracts and Git

The existing architecture was reused. No domain contract change was made in this finalization. Guided Windows setup is an authorized handover improvement. Engineering scoring/message limits remain assumptions. HEAD remains efb1e04 on main, with local changes preserved and uncommitted.

## Next action

Candidate review follows the final submission checklist. The latest handoff records the complete local state and outstanding external actions.

