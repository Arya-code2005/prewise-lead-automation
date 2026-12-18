# Project Status

| Step | Description | Status | Progress | Latest verification / checkpoint |
|---|---|---|---:|---|
| 01 | Project initialization and repository setup | COMPLETED | 100% | User-reported acceptance and local verification; `e05d100` historical checkpoint |
| 02 | Architecture and domain contracts | COMPLETED | 100% | Completed and committed before Step 03 |
| 03 | Database and repository layer | COMPLETED | 100% | 30 tests and Ruff passed per user; final checkpoint `dfb139e` |
| 04 | Lead status state machine | COMPLETED | 100% | 37 tests and Ruff passed per user; checkpoint `ddfd04f` |
| 05 | Instagram and website lead capture | COMPLETED | 100% | 43 tests and Ruff passed per user; checkpoint `09dc21c` |
| 06 | Payload normalization | COMPLETED | 100% | 48 tests and Ruff passed per user; checkpoint `a376ec5` |
| 07 | Deduplication and webhook idempotency | COMPLETED | 100% | 55 tests and Ruff passed per user; checkpoint `cf503e9` |
| 08 | LLM provider integration and structured extraction | COMPLETED | 100% | Mocked provider suite/Ruff passed; user later verified live Gemini smoke |
| 09 | Qualification and clarification workflow | COMPLETED | 100% | Completed before Step 10 checkpoint |
| 10 | Deterministic scoring engine | COMPLETED | 100% | 143 tests and Ruff passed at user-reported Step 10 checkpoint `e7212c4` |
| 11 | Routing and simulated automated actions | COMPLETED | 100% | 177 passed, 0 failed, 1 existing warning; Ruff passed; local changes uncommitted |
| 12 | Reliability, retries, and recovery | COMPLETED | 100% | User reports 190 passed, Ruff passed, committed at `adae87f` on `main` |
| 13 | Guardrails, privacy, and audit logs | COMPLETED | 100% | Codex verification: 207 passed, 0 failed, 1 existing warning; Ruff passed; local changes uncommitted |
| 14 | Synthetic dataset and evaluation harness | IMPLEMENTED | 100% | 40 synthetic scenarios; offline validator passed; 212 tests passed, 1 existing warning; Ruff passed |
| 15 | Prompt comparison and failure analysis | PARTIAL — LIVE EVALUATION BLOCKED | 90% implementation; 23.75% historical live case-variant coverage | Historical results preserved; corrected-revision pilot failed locally with sanitized network error; ledger 23/150 |
| 16 | Documentation and product requirements | NOT_STARTED | 0% | Awaiting authorization |
| 17 | Integration testing and final bug fixes | NOT_STARTED | 0% | Awaiting authorization |
| 18 | Demo preparation and release | NOT_STARTED | 0% | Awaiting authorization |

## Step 13B safety correction

Step 13B is complete as an offline safety correction. The original production opt-out precheck missed trailing `STOP` inside a longer inquiry and explicit variants such as “do not message me again”; the evaluator quarantine prevented extraction but did not establish production enforcement. Deterministic opt-out wording now covers these forms, case/punctuation/apostrophe variants, and representative Hinglish, while ordinary negatives such as “I don't have a budget right now” remain non-opt-outs. Final regression: 257 passed, 0 failed, one existing Starlette/HTTPX TestClient deprecation warning; Ruff passed. Frozen dataset SHA-256 verified unchanged. No live Gemini calls or commits were made. The Step 15 live run remains quota-blocked and partial.

## Current implementation

Steps 11–13 connect capture through normalization, deduplication, qualification/clarification, deterministic scoring, safety-first routing, simulated actions, and local recovery. HOT leads receive demo-only slots and can be booked only after explicit selection. WARM leads receive validated-fact follow-up; COLD leads are parked. Guardrail and opt-out checks stop unsafe outreach, and workflow decisions are linked in audit records.

The user-reported live Gemini verification is: model `gemini-3.5-flash-lite`, prompt v1, 1,860.62 ms, 212 input tokens, 301 output tokens, 513 total tokens, valid Qualification. This is not a Codex-executed test. `qualification_v1` remains the default; v2 remains reserved for Step 15.

Step 11 adds `BOOKED` to the status enum and permits `SCORED -> BOOKED`; this is an additive contract change needed to represent successful booking. The three-message default is an engineering assumption, not an approved business policy.

Step 12 implements bounded classified retries, deferred Retry-After handling, sanitized error queue metadata, safe simulated action retry, booking confirmation recovery, stale qualification recovery, and an operator recovery CLI. Step 13 adds deterministic pre-extraction safety checks, structured Gemini system/user separation, persisted review reasons, shared audit redaction, and audit metadata. Its SQLite migration adds `audit_logs.metadata_json`; domain contracts remain unchanged. See [reliability and recovery](../docs/reliability_and_recovery.md), [guardrails and privacy](../docs/guardrails_and_privacy.md), and the Step 12/13 final reports.

## Verification note

Codex-executed Step 11 verification used isolated temporary SQLite databases, FakeLLMClient, and simulated-only adapters. Full suite: 177 passed, 0 failed, with one existing Starlette/HTTPX TestClient deprecation warning. Ruff: all checks passed. The offline CLI HOT workflow and explicit booking-selection commands succeeded. No live Gemini call, real message, production calendar call, or Git commit was made during Step 11.

Step 12 verification and checkpoint were user-reported: 190 passed, Ruff passed, commit `adae87f` on `main`. Codex-executed Step 13 verification: `.venv\Scripts\python.exe -m pytest -v` reported 207 passed, 0 failed, and one non-blocking Starlette/HTTPX TestClient deprecation warning; Ruff passed. Tests used synthetic inputs, isolated SQLite, fake LLM, and simulated adapters. No live provider call, real message, or booking was performed. Step 13 changes are local and uncommitted on `main` at base `adae87f`.

Step 14 added the frozen synthetic dataset at `evaluation/datasets/lead_cases_v1.jsonl` (40 records: 36 independent and 4 replay/dedup cases). Its SHA-256 remains `74e0d35ec3c49792140da6f7c577dcc52482efa7f3d6102115d8ee2bf67044d2`. The original Step 15 live run remains preserved under workflow revision `a235651cfdbc5df8db056acb5b86ab31f9004b103eea3893fffb40ce1f2738bf`; it stopped on 429/rate_limit with 22/150 request attempts including smoke. Exact provider quota subtype/limit/retry delay were not retained. v1 has 17 complete plus one incomplete row; v2 has two complete rows. The initial Step 15B corrected revision was `b6dff1d706e358f50d00794819a4950c62f53f2f0491e047e19052a273235c57`; Step 13B broadens phrase coverage at workflow revision `1021fe45782411f32890894024cef39e5d7b0e190f1ef76b8fa3beb0a23174ce`. Four deterministic frozen opt-out checks (two cases x two prompt tags) passed with zero provider/LLM calls at this final revision; a separately named artifact preserves the earlier Step 15B run. They are not merged with live results. Paired live report uses only the two completed shared cases and is explicitly limited. `qualification_v1` remains default. Final regression: 257 passed, 0 failed, 1 existing Starlette/HTTPX TestClient deprecation warning; Ruff passed.

Step 15C readiness check confirmed the dataset and prompt hashes and corrected workflow revision; `.env` configuration was present without exposing its value. One single-attempt corrected-revision pilot failed with sanitized `network` category and no HTTP status, so provider quota was not tested. It is recorded as one attempt: shared ledger **23/150**, **127 remaining**. Corrected run is separate and incomplete (v1 pilot 0/1, v2 0/40, paired n=0); historical live metrics are not silently mixed. Offline deterministic replay/dedup cases DUP-01 through DUP-04 passed **4/4** with no provider calls; cross-channel cases DUP-02/03 use evaluation-only identity fixtures. Opt-out offline audit remains **4/4**, separate from live metrics. Latest full suite: 257 passed, 0 failed, one existing deprecation warning; Ruff passed. Network access blocks further live evaluation; Step 15 remains partial and Step 16 is not ready.
