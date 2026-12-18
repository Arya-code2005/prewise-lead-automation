# Step 17 final report

Status is COMPLETE FOR LOCAL VERIFICATION on Windows/Python 3.12. The actual command/result summary is `verification_summary.json`. Reports 01 through 06 cover the subtasks.

## Tests and installation

Transferred-dependency environment full suite passed 259 tests with zero failures and one existing warning in 54.77 seconds. Fresh-install environment full suite passed 259 tests with zero failures and the same warning in 56.23 seconds. Ruff and frozen dataset validation passed. Fresh editable installation and `pip check` passed. The fresh resolved package list is retained.

## Runtime and demo

A real local uvicorn process passed root, health, Swagger/OpenAPI, both capture APIs, invalid payload and duplicate external ID checks. The database retained two CRM leads/events and no capture-triggered outbound action. Existing integration tests cover database failure HTTP 503.

All six scenarios ran using isolated databases from the normal checkout and a clean source-only copy. The demo integration test passed explicit slot selection, BOOKED state, repeated selection, zero duplicate actions, opt-out and recovery. Guided Windows setup and interactive booking passed. Before/after hashes confirm private configuration and original environment configuration were preserved.

The extracted handover bundle passed full guided setup from source, another 259-test run, Ruff and the offline demo without private configuration or a copied environment. Its runtime/test source bytes match the verified checkout. Evidence is in `newcomer_verification.json`.

## Security and integrity

The final release scan reports no matching configured/provider-format credentials in candidate text files or reachable Git history, no tracked private environment/database paths, no broken local Markdown targets and no changed original artifacts among the 27 preserved files checked. The request ledger changed as expected before final QA and remains 52/150 used. Email domains found were example domains. This is a limited pattern/provenance review.

## Changes, limits and next action

The evaluator timeout metadata fix and regression were completed before this final verification. New demo and guided setup scripts reuse the existing workflow and adapters. No scoring/prompt/ground-truth tuning or domain contract change occurred. A copied environment is handled without replacing the original. All work remains uncommitted.

One existing TestClient warning, incomplete live coverage, heuristic safety/confidence, simulated actions and production concurrency/authentication limits remain. Python 3.11 and Linux were not freshly verified. Candidate review and recording/release steps follow the submission checklist.
