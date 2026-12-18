# Step 17.02 - End-to-end routes, booking, replay and recovery

Status is COMPLETE. This report was consolidated after the actual verification, with no independent per-document test run implied.

## Objective and completed work

All six scenarios, explicit booking, selection replay, no extra actions, opt-out and recovery passed using fake/simulated adapters.

## Files and evidence

scripts/demo.py, tests/integration/test_demo_cli.py, reports/step_17/demo_verification.json

## Verification

Shared final commands were .venv-local/Scripts/python.exe -m pytest -q, the fresh-install interpreter -m pytest -q, -m ruff check ., and evaluation/validate_dataset.py. Both full suites passed 259 tests with zero failures and one existing warning. Runtime/API/demo and page checks are recorded in the corresponding JSON artifacts.

Documentation-only acceptance uses content review, links and executed documented entry points. Security results are limited to the scan and provenance methods described in the final report.

## Blockers, bugs and limits

Live Gemini evaluation remains 27/80 after HTTP 429. The shared ledger is 52/150 used. Candidate personal review, video recording/upload, Git publication and submission remain manual. Frozen prompts, scoring rules and labels were preserved.

## Decisions, contracts and Git

The existing architecture was reused. No domain contract change was made in this finalization. Guided Windows setup is an authorized handover improvement. Engineering scoring/message limits remain assumptions. HEAD remains efb1e04 on main, with local changes preserved and uncommitted.

## Next action

Candidate review follows the final submission checklist. The latest handoff records the complete local state and outstanding external actions.

