# Step 14 Final Report — Synthetic Evaluation Dataset

**Implementation status:** Complete (100%). Dataset creation, independent annotations, offline validation, methodology, tests, and reports are finished. Step 15 has not started.

## Dataset

- **Location/version:** `evaluation/datasets/lead_cases_v1.jsonl`, manifest version `1.0.0`.
- **SHA-256:** `74e0d35ec3c49792140da6f7c577dcc52482efa7f3d6102115d8ee2bf67044d2`.
- **Total:** 40 scenarios: 36 independent inquiries and 4 duplicate/replay workflow scenarios.
- **Primary categories:** HOT 8; WARM 7; COLD 6; ambiguous 6; adversarial/sensitive 5; noisy/informal 4; duplicate/replay 4.
- **Source coverage:** 20 records tagged WEBSITE, 16 INSTAGRAM, 4 MULTI. The four MULTI scenarios contain website and Instagram events. Across the event stream there are 26 website and 20 Instagram events.
- **Multi-turn/opt-out:** AMB-04 is a two-turn clarification case; AMB-05 records a timeout in evaluator-only workflow context with no fabricated customer reply. Opt-out appears in WARM-07 and COLD-06. The four DUP records are multi-event workflow cases.

## Ground truth and methodology

Expected facts, score ranges/classes, routes, review outcomes, identity/dedup outcomes, action expectations, and rationales were manually assigned from documented project rules. They are synthetic rubric annotations, not observed customer conversion outcomes. No Gemini, FakeLLMClient, scoring engine, routing engine, or qualification workflow generated labels. No live model evaluation or cost estimate was made.

Only the record `input` projection is permitted as model input; `expected`, rationales, and workflow setup are evaluator-side. DUP-02/03 use synthetic workflow-layer normalized email/phone identity fixtures. Instagram raw capture does not accept email or phone, so these fixtures do not claim that production capability.

The methodology defines classification, extraction, routing/safety, deduplication, reliability, and performance metrics and a frozen-dataset comparison protocol for `qualification_v1` and `qualification_v2`. Prompt review found v2 is substantively different in its treatment of clarification context and evidence-backed corrections, but is less explicit than v1 about some output fields, including `missing_critical_fields` and `consultation_requested`. V2 was not changed or tuned against the frozen labels.

## Verification

- Offline dataset validator: **passed**, 40 records; final SHA-256 matches manifest.
- Focused dataset tests: **5 passed**.
- Full pytest: **212 passed, 0 failed, 1 warning**. The warning is the existing Starlette/HTTPX TestClient deprecation warning.
- Ruff: **all checks passed**.
- Static data checks include category distribution, unique IDs, classification score ranges, workflow enums/outcomes, duplicate references, multi-turn ordering, reserved synthetic email conventions, rationale presence, leakage projection, and hash reproducibility.

## Scope and remaining limitations

- No production business logic or domain contracts were changed.
- Synthetic size and rubric-derived annotations do not establish real-world accuracy, prevalence, conversion performance, or provider drift.
- Cross-channel identity fixtures have the Instagram schema limitation described above.
- The lightweight validator is purpose-built for dataset invariants; the optional `jsonschema` package was unavailable, so the JSON Schema document was not validated with a third-party schema engine.
- No mandatory Step 14 blocker remains. Step 15 model evaluation and prompt comparison have not been executed and require the next authorized step.

## Reports and Git

All nine retrospective reports (`14_01` through `14_09`) and this final report are present. Project status, handoff, known issues, requirements traceability, and decisions were updated. The user-reported starting checkpoint was `2a214f6` on `main`, clean. No commit was attempted; Step 14 changes are local and uncommitted. Final working-tree status is recorded in the completion message.
