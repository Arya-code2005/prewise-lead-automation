# Step 17.04 - Security, link and preservation review

Status is COMPLETE WITH PATTERN-SCAN LIMITS. This report was consolidated after the actual verification, with no independent per-document test run implied.

## Objective and completed work

Configured-key/provider-format scans and Git-history review found no matching credentials. Final scan records links and original-artifact preservation. Fixture domains are example domains.

## Files and evidence

scripts/verify_release.py, reports/step_17/security_and_integrity.json

## Verification

Shared final commands were .venv-local/Scripts/python.exe -m pytest -q, the fresh-install interpreter -m pytest -q, -m ruff check ., and evaluation/validate_dataset.py. Both full suites passed 259 tests with zero failures and one existing warning. Runtime/API/demo and page checks are recorded in the corresponding JSON artifacts.

Documentation-only acceptance uses content review, links and executed documented entry points. Security results are limited to the scan and provenance methods described in the final report.

## Blockers, bugs and limits

Live Gemini evaluation remains 27/80 after HTTP 429. The shared ledger is 52/150 used. Candidate personal review, video recording/upload, Git publication and submission remain manual. Frozen prompts, scoring rules and labels were preserved.

## Decisions, contracts and Git

The existing architecture was reused. No domain contract change was made in this finalization. Guided Windows setup is an authorized handover improvement. Engineering scoring/message limits remain assumptions. HEAD remains efb1e04 on main, with local changes preserved and uncommitted.

## Next action

Candidate review follows the final submission checklist. The latest handoff records the complete local state and outstanding external actions.

