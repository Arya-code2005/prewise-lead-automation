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

| Instagram/website capture | 05 | `app/capture/`, `app/main.py` | integration capture tests | Implemented; 43 tests pass, DB-failure injection remains untested |
| Capture payload persistence and additive upgrade | 05 | webhook payload_json migration | legacy SQLite migration check | Verified; existing event retained and repeat init safe |

| Step 06 channel normalization and cleaners | 06 | `app/capture/normalization.py` | normalization unit tests | Complete; 48-test suite passes |
| Persisted-event normalization and failure handling | 06 | capture service/API | integration tests | Complete; malformed payload explicit; DB failure generic 503 |
| Normalization docs and reports | 06 | `docs/normalization.md`, `reports/step_06/` | review | Complete |

| Identity conflict human review marker and replay safety | 07 | `app/capture/resolution.py` | identity conflict integration test | Implemented and tested |
| Existing opt-out/closed/handover and qualification/score preservation | 07 | resolution service | parameterized integration test | Tested |
| Concurrent uniqueness recovery and full cross-channel identity matrix | 07 | pending | pending | IN_PROGRESS |

| Identity uniqueness conflict recovery | 07 | `app/capture/resolution.py` | deterministic two-session injection | Bounded rollback/re-read/re-resolve verified |
| Identity conflict review marker and existing lead protection | 07 | resolver and webhook event | integration tests | Verified |
| Simultaneous writer stress test | 07 | SQLite file DB | not performed | Limitation documented; SQLite serializes writes |
