# Requirements Traceability

| Requirement | Step | Source | Verification | Status |
|---|---:|---|---|---|
| Scaffold, env, minimal API | 01 | app/, config | prior Step 01 report | Complete |
| Domain enums/models/schema/interfaces | 02 | app/domain/, schemas/ | prior Step 02 report; 17 tests | Complete |
| Engine/session/init and seven ORM tables | 03 | app/repositories/ | Step 03B reports; isolated SQLite | Complete |
| Lead CRUD, contact identity, qualification/score hydration | 03 | lead_repository.py | 30 tests reported | Complete |
| Identity/webhook/action constraints | 03 | ORM constraints and supporting.py | uniqueness tests reported | Complete |
| Activity/error/audit persistence | 03 | ORM/supporting.py | persistence tests reported | Complete |
| Boundaries, FK, rollback, credential pattern masking | 03 | models.py, tests | direct DB and stored-value assertions reported | Complete |
| Schema docs and ten subtask reports | 03 | docs/database_schema.md, reports/step_03 | file inspection | Complete |
| State machine and all later workflow | 04–18 | planned | not in scope | NOT_STARTED |

| State transition policy/service | 04 | `app/domain/state_machine.py`, `app/services/lead_transition.py` | unit/integration tests | Implemented and verified; 37 suite tests pass |

| Instagram/website capture | 05 | `app/capture/`, `app/main.py` | integration capture tests | Implemented; capture database failure returns HTTP 503 under injection |
| Capture payload persistence and additive upgrade | 05 | webhook payload_json migration | legacy SQLite migration check | Verified; existing event retained and repeat init safe |

| Step 06 channel normalization and cleaners | 06 | `app/capture/normalization.py` | normalization unit tests | Complete; 48-test suite passes |
| Persisted-event normalization and failure handling | 06 | capture service/API | integration tests | Complete; malformed payload explicit; DB failure generic 503 |
| Normalization docs and reports | 06 | `docs/normalization.md`, `reports/step_06/` | review | Complete |

| Identity conflict human review marker and replay safety | 07 | `app/capture/resolution.py` | identity conflict integration test | Implemented and tested |
| Existing opt-out/closed/handover and qualification/score preservation | 07 | resolution service | parameterized integration test | Tested |
| Concurrent uniqueness recovery and full cross-channel identity matrix | 07 | resolver/tests | controlled uniqueness injection plus cross-channel tests | Implemented; simultaneous writer stress remains limited by SQLite |

| Identity uniqueness conflict recovery | 07 | `app/capture/resolution.py` | deterministic two-session injection | Bounded rollback/re-read/re-resolve verified |
| Identity conflict review marker and existing lead protection | 07 | resolver and webhook event | integration tests | Verified |
| Simultaneous writer stress test | 07 | SQLite file DB | not performed | Limitation documented; SQLite serializes writes |

| Gemini generateContent and responseJsonSchema request/response parsing | 08 | `app/adapters/llm/clients.py`, `tests/unit/test_gemini_client.py` | mocked HTTP request/response tests | Verified; live API subsequently user-verified with gemini-3.5-flash-lite, prompt v1, 1,860.62 ms, 212 input/301 output/513 total tokens, valid Qualification |
| Gemini-supported schema conversion: refs, null unions, enum, evidence required fields, Decimal as string | 08 | `app/adapters/llm/gemini_schema.py` | inspect actual outbound request body | Verified; Qualification Pydantic validation remains authoritative |
| Provider errors, bounded retry/repair, metadata and secret sanitization | 08 | Gemini adapter and extraction service | mocked error matrix | Verified; 79 total tests pass |
| Synthetic live smoke script | 08 | `scripts/smoke_test_llm.py` | manual authenticated invocation | Implemented; user later reported successful live smoke verification (gemini-3.5-flash-lite, prompt v1, valid Qualification) |

| Captured event to persisted qualification with out-of-transaction LLM call | 09 | `app/services/qualification_workflow.py` | isolated SQLite workflow tests, separate writer during call | Verified; status and opt-out rechecked before commit |
| Deterministic critical-field completeness | 09 | `app/services/qualification_policy.py` | unknown, missing and complete qualification cases | Verified; need, budget, timeline, decision-maker assumption documented |
| Bounded clarification questions and response merge/correction | 09 | workflow service and v2 prompt | max-two, dedup, preserve facts, evidence-backed correction, exhaustion | Verified; no messages delivered |
| No-response, opt-out and sensitive review paths | 09 | workflow/policy services | explicit expiration and safety tests | Verified; no scheduler; phrase detection limited |
| Step 09 full regression and Ruff | 09 | `tests/integration/test_qualification_workflow.py` | full pytest and Ruff | 111 passed, 0 failed, 1 existing warning; Ruff passed |

| Versioned deterministic scoring factors (10 points) | 10 | app/services/scoring_rubric.py | Parametrized/unit cases for factor points and missing values | Verified |
| HOT/WARM/COLD thresholds and HOT eligibility override | 10 | app/services/scoring_engine.py | Boundary, HOT eligible and overridden cases | Verified |
| Deterministic confidence, consistency and low-confidence review signal | 10 | app/services/scoring_engine.py | Evidence/conflict and low-confidence tests | Verified |
| CRM score persistence, duplicate suppression, rescore and stale snapshot rejection | 10 | app/services/lead_scoring.py | Isolated SQLite integration suite | Verified |
| Atomic score/status/activity and protected/safety paths | 10 | app/services/lead_scoring.py | Failure injection, opt-out, sensitive, injection, conflict cases | Verified |
| Step 10 full regression and Ruff | 10 | tests/ | pytest: 139 passed, 0 failed, 1 existing warning; Ruff passed | Verified |

| Deterministic safety-first routing, HOT/WARM/COLD paths and persisted decision reasons | 11 | routing service and workflow tests | isolated fake-provider workflow | Implemented; full regression recorded in Step 11 report |
| Versioned message templates, clarification delivery, message cap, opt-out recheck | 11 | template renderer/action orchestrator | isolated workflow tests | Implemented; three-message default is engineering assumption |
| Simulated messaging/calendar, explicit slot choice, booking/action idempotency and persistence | 11 | simulated adapters, action ledger | integration and adapter tests | Implemented; no real messages or meetings |
| Capture-to-action workflow entry point | 11 | workflow service and scripts/run_workflow.py | offline FakeLLMClient CLI demonstration | Implemented; Gemini path uses configured provider without fake fallback |
| Step 11 full regression and Ruff | 11 | tests/ | full pytest and Ruff | 177 passed, 0 failed, 1 existing Starlette/HTTPX warning; Ruff passed |

| Step 12 failure classification and bounded retry/backoff | 12 | pp/services/retry_policy.py, Gemini/extraction services | deterministic policy and mocked provider tests | Verified: 190 passed; Ruff passed |
| Step 12 CRM rollback, deferred retry and stale qualification recovery | 12 | qualification workflow, database migration, error queue | isolated SQLite rollback/recovery cases | Verified; no false queue persistence claim during DB outage |
| Step 12 error queue, deduplication and bounded manual recovery CLI | 12 | error queue repository, scripts/recover.py | persistence and synthetic CLI tests | Verified; operator-triggered only |
| Step 12 safe action retry, idempotency, booking and opt-out protections | 12 | action orchestration and action ledger | recovery and workflow integration tests | Verified with simulated adapters; external exactly-once delivery not claimed |
| Step 12 regression and lint | 12 | tests | pytest and Ruff | 190 passed, 0 failed, 1 existing warning; Ruff passed |

| Deterministic safety precedence, injection/sensitive review, protected statuses | 13 | `qualification_policy.py`, safety/action workflows | synthetic pre-extraction, scoring/routing and opt-out integration cases | Verified in 207-test suite; heuristic coverage only |
| Gemini prompt isolated as system instruction; strict Qualification schema | 13 | `app/adapters/llm/clients.py`, domain model | mocked request-body and extra-field validation tests | Verified; `qualification_v1` artifact unchanged; no live post-change call |
| Approved v1 templates, safe personalization, simulated availability and explicit slot selection | 13 | message templates/action orchestration | template, message-cap and booking tests | Verified; all external effects remain simulated |
| Recursive PII/credential redaction for audit/error copies | 13 | `app/security/redaction.py`, audit/error repositories | nested synthetic PII, secret, URL and persisted audit tests | Verified; not complete anonymization |
| Qualification, safety, score, route, action and recovery audit correlation | 13 | audit repository and workflow services | end-to-end event-to-action audit test and migration preservation test | Verified; additive `metadata_json`; local SQLite audit is not tamper-evident |
| Persisted human-review reasons and opt-out cancellation | 13 | error queue and shared safety action | complaint/legal/abuse/human/injection/low-confidence/conflict plus pending retry and booked opt-out tests | Verified; review is operator-visible through existing CLI |
| Step 13 regression, Ruff and ignore rules | 13 | `tests/`, `.gitignore` | pytest 207 passed, Ruff passed, `git check-ignore` for `.env`, `.venv`, `*.db` | Verified; 1 existing Starlette/HTTPX warning |
| Frozen 40-case synthetic dataset and required distribution | 14 | `evaluation/datasets/lead_cases_v1.jsonl`, manifest | offline validator | Implemented; 36 independent + 4 workflow cases; hash in manifest |
| Independent ground truth and leakage boundary | 14 | dataset expected fields, `model_input()` | focused offline tests | Manual rubric annotations; only `input` projection is permitted |
| Dataset validation, synthetic convention and reproducible hash | 14 | `evaluation/validate_dataset.py` | validator and unit tests | Verified; 5 focused tests passed |
| Evaluation metric definitions and v1/v2 comparison protocol | 14 | `docs/evaluation_methodology.md` | document review | Prepared; no model evaluation performed |
| Step 14 full regression and Ruff | 14 | `tests/` | pytest and Ruff | pytest 212 passed, 0 failed, 1 existing warning; final Ruff result in final report |
| Step 15 frozen hash and ground-truth leakage boundary | 15 | evaluation runner and frozen v1 dataset | validator, hash check, offline leakage test | Hash verified; expected fields are evaluator-side only |
| Step 15 runner, isolated workflows, incremental resume and bounded budget | 15 | evaluation/runner.py, evaluation/results/ | offline fake-client tests; live Gemini ledger | Implemented; live run stopped after quota/rate limit at 22/150 counted attempts |
| Step 15 classification, extraction, routing/safety, dedup and performance reporting | 15 | evaluation/metrics.py, reporting.py | actual partial per-case results | Partial only; v1 17 complete plus one incomplete, v2 2 complete; unequal samples prevent final comparison |
| Step 15 docs, eleven retrospective reports, and regression | 15 | docs/evaluation_report.md, reports/step_15/ | full pytest and Ruff | 219 passed, 0 failed, 1 existing warning; Ruff passed; final evaluation remains blocked by quota |
| Step 15B production opt-out wording and extraction/outbound protection | 15B | qualification policy and safety/action workflow | cross-channel phrase matrix, no-provider and no-action assertions; pending retry regression | General opt-out phrase coverage fixed; no live requests |
| Step 15B evaluation revision integrity and persistent budget | 15B | evaluation runner, run manifests and shared ledger | revision-mismatch resume guard, shared ledger path test | Original and corrected runs kept separate; 22/150 consumed |
| Step 15B paired comparison and corrected opt-out audit | 15B | evaluation reporting and offline safety audit | paired-report test; deterministic offline audit | Paired live sample n=2; corrected opt-out checks 4 rows, 0 provider calls |
| Step 15B quota diagnosis and regression | 15B | saved sanitized rate-limit metadata and tests | saved attempt inspection, pytest and Ruff | Only rate_limit is available; subtype, limit and retry delay unavailable |

| Deterministic opt-out wording before extraction and routing | 13B | qualification_policy.py | independent English/Hinglish phrase matrix on both channels; negative statement checks | Implemented; tests passed; heuristic coverage remains limited |
| Prevent outreach/retries after opt-out and preserve successful booking | 13B | workflow, safety actions, action recovery | no-provider checks; failed-action retry; post-booking opt-out; replay | Verified; no domain contract change |
| Preserve Step 15 evidence and frozen input integrity | 13B | evaluation artifacts and offline audit | dataset validator/hash; revision-tagged offline audit | Dataset hash unchanged; 4 deterministic rows, 0 provider calls; separate from live results |
| Step 13B full offline regression and lint | 13B | tests/, Ruff | pytest -v; ruff check . | 257 passed, 0 failed, 1 existing warning; Ruff passed |

| Corrected-revision single-attempt live pilot and run separation | 15C | evaluation runner, request ledger, corrected output directory | one budgeted v1 pilot | 1 attempt recorded; sanitized network error, no HTTP status; no further calls; corrected run separate |
| Offline exact replay, cross-channel identity, conflict and duplicate-action checks | 15C | offline_dedup_audit.py; isolated resolution workflows | DUP-01..DUP-04 deterministic replay audit | 4/4 passed; 0 provider calls; DUP-02/03 use evaluation-only fixtures |
| Fair paired comparison and exact-denominator partial metrics | 15C | historical and corrected evaluation artifacts | paired report and metric artifacts | historical paired n=2 on original revision; corrected paired n=0; no mixed revisions |
| Step 15C full regression and lint | 15C | tests/, Ruff | pytest -v; ruff check . | 257 passed, 0 failed, 1 existing warning; Ruff passed |
