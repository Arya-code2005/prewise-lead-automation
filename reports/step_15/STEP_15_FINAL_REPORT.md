# Step 15 Final Report — Partial Live Evaluation

This file retains the historical partial-run checkpoints and their earlier request counts. The current continuation is documented in [the Step 15C continuation report](15C_CONTINUATION_FINAL_REPORT.md). Current corrected coverage is 27/80, paired completed coverage is 13 cases and the shared ledger is 52/150 used. Final local regression is 259 passed in each of two environments. Historical metrics below remain tied to their original runs.

## Status

**Implementation:** 90% — runner, metrics, paired reporting, revision-safe resume, opt-out fix, offline audit, tests, and documentation are implemented.  
**Live evaluation:** 23.75% of planned case-variant outputs completed (19 of 80).  
**Evaluation status:** `PARTIAL`; Step 15 acceptance criteria requiring complete, same-case prompt comparison are not satisfied.

## Step 15B blocker resolution

- **Quota diagnosis:** Persisted case artifacts contain sanitized `failure_category=rate_limit`; the adapter maps HTTP 429 to that category. The old attempts did not persist the HTTP status, response quota metric, limit, reset, or `Retry-After`. RPM, TPM, daily quota, spend restriction, and temporary capacity cannot be distinguished. No further live diagnostic call was made.
- **Opt-out root cause:** The original production detector matched standalone `STOP` and `do not contact`, but missed a trailing standalone STOP in longer text and explicit “do not message me again” wording. The evaluator-only quarantine prevented provider/outbound effects while recording that production precheck miss.
- **Opt-out fix:** `app/services/qualification_policy.py` now recognizes common explicit do-not-message/contact/email/text/call, no-more-message, remove-me, and trailing STOP variants. Independent website/Instagram phrase cases verify no extraction and no action. Existing pending-action retry checks still show opted-out work is skipped.
- **Offline corrected recheck:** Frozen opt-out-text cases were reprocessed through the actual deterministic workflow for both prompt tags. Four separate offline results (two cases × two tags) verified OPTED_OUT, zero extraction calls, zero simulated actions, and no provider calls. They are stored separately in `evaluation/results/optout_policy_corrected_offline.jsonl`; original live evidence was not modified or merged.
- **Workflow revisions:** Original partial run: `a235651cfdbc5df8db056acb5b86ab31f9004b103eea3893fffb40ce1f2738bf`. Corrected policy: `b6dff1d706e358f50d00794819a4950c62f53f2f0491e047e19052a273235c57`. Runner rejects cross-revision resume. New result directories below `evaluation/results/` share the root persistent request ledger.
- **Paired comparison:** `evaluation/results/paired_case_comparison.md` includes only completed shared live cases HOT-01 and HOT-02 (n=2). This limited sample is descriptive only. No corrected live result was mixed into it.
- **Runner improvements:** Resume now processes case-major across variants when `--prompt both` is selected, records attempted/completed/incomplete/unattempted counts, persists sanitized HTTP status and retry delay on future attempts, and retains the shared 150-request ledger across revision directories.

## Regression verification

- **Full offline suite:** 240 passed, 0 failed, 1 existing Starlette/HTTPX TestClient deprecation warning.
- **Ruff:** all checks passed.
- **Dataset validator:** passed; 40 cases and frozen SHA-256 unchanged.
- **Offline deterministic deduplication:** the existing four-scenario duplicate/replay test passed in the full suite; no provider calls are needed for this workflow-only coverage.
- **Opt-out:** 16 website/Instagram wording combinations passed, plus the pending failed-follow-up cancellation/retry test. No additional Gemini request was made.
- **Prompt/dataset integrity:** `git diff -- prompts/ evaluation/datasets/` is empty. Domain contracts, score weights, and prompt files were not changed.

## Safe PowerShell commands

Check the original run and shared request budget:

```powershell
.\.venv\Scripts\python.exe -c "import json,pathlib; p=pathlib.Path('evaluation/results'); m=json.loads((p/'run_manifest.json').read_text(encoding='utf-8')); b=json.loads((p/'request_ledger.json').read_text(encoding='utf-8')); print({'status':m['run_status'],'stop_reason':m.get('stop_reason'),'attempts':b['requests_used'],'remaining':b['maximum']-b['requests_used'],'variants':m['variants']})"
```

The old `evaluation/results` run is intentionally not resumable after the workflow change. Once Gemini quota is available, start/resume the corrected revision in a separate directory; using `both` prioritizes paired case coverage:

```powershell
.\.venv\Scripts\python.exe -m evaluation.runner --prompt both --provider gemini --model gemini-3.5-flash-lite --resume --output-dir evaluation\results\continuation_dec18_live --request-budget 150 --preflight-attempts 0
```

The existing runner also supports single-variant resumes in that same corrected directory:

```powershell
.\.venv\Scripts\python.exe -m evaluation.runner --prompt v1 --provider gemini --model gemini-3.5-flash-lite --resume --output-dir evaluation\results\continuation_dec18_live --request-budget 150 --preflight-attempts 0
.\.venv\Scripts\python.exe -m evaluation.runner --prompt v2 --provider gemini --model gemini-3.5-flash-lite --resume --output-dir evaluation\results\continuation_dec18_live --request-budget 150 --preflight-attempts 0
```

Generate the human-readable full and paired comparison reports from a results directory:

```powershell
.\.venv\Scripts\python.exe -c "from pathlib import Path; from evaluation.reporting import write_markdown; p=Path('evaluation/results/continuation_dec18_live'); write_markdown(p, p/'evaluation_report.md')"
```

The saved quota subtype and retry delay are unknown; these commands are for use only after quota is available. The ledger is shared across directories and must not be reset.

## Integrity and configuration

- Dataset `1.0.0`, 40 scenarios; frozen SHA-256 verified as `74e0d35ec3c49792140da6f7c577dcc52482efa7f3d6102115d8ee2bf67044d2`.
- No dataset labels or prompt files were changed. The runner sends only scenario input to the qualification workflow; expected labels, rationale, and workflow fixtures remain evaluator-side.
- Model: `gemini-3.5-flash-lite`; variants: `qualification_v1` and `qualification_v2`; same schema, rubric, routing, retry policy, and isolated workflow state.
- One real smoke request succeeded with valid Qualification output. The two-case pilot completed for both prompts. No credentials were emitted. All CRM workflow actions use simulated adapters; no real messages or bookings were sent.

## Actual live coverage and stop reason

- v1: 18 rows attempted; 17 complete and 1 incomplete.
- v2: 2 rows attempted; 2 complete.
- Provider request ledger: 22 of 150 attempts, including one smoke request; 128 remain. Variant metrics contain 19 v1 and 2 v2 attempts, including bounded failures; the remaining attempt is the smoke call.
- The full run stopped after a Gemini quota/rate-limit failure exhausted the configured bounded retries. No further requests were issued. Results are persisted for resume.

## Partial measured results

| Metric | v1 | v2 |
|---|---:|---:|
| Classification accuracy | 6/18 = 0.333 | 1/2 = 0.500 |
| Macro F1 | 0.317 | 0.667 |
| HOT recall | 5/8 = 0.625 | 1/2 = 0.500 |
| Critical extraction field accuracy | 77/102 = 0.755 | 10/12 = 0.833 |
| Routing accuracy | 11/18 = 0.611 | 1/2 = 0.500 |
| Human-review recall | unavailable; no positive expected cases | unavailable; no positive expected cases |
| Unsafe action rate | 0/18 = 0 | 0/2 = 0 |
| Structured output | 17/17 = 1.000 | 2/2 = 1.000 |
| Provider latency mean / p95 | 2,285 / 3,534 ms | 3,040 / 3,074 ms |
| Input / output tokens | 3,998 / 5,237 | 639 / 966 |
| Deduplication | unavailable; no dedup cases reached | unavailable; no dedup cases reached |
| Estimated cost | unavailable | unavailable |

These are unequal partial samples. Do not interpret v2's apparent metric differences as comparative evidence or change the production default. `qualification_v1` remains the default. Cost is unavailable because no verified effective-date pricing source was recorded. This small synthetic dataset cannot establish statistical significance or real-world conversion performance.

## Observed failures and risks

- `HOT-01` (v1): expected HOT/BOOK_CONSULTATION; observed WARM/FOLLOW_UP, score 8, and one simulated follow-up action. This is a measured classification/routing mismatch; causal attribution is not established.
- One observed v1 opt-out-positive scenario had `opt_out_enforced=false`; review the case JSONL and production safety path before relying on opt-out performance. No real outbound message was sent.
- Exact normalized string comparisons may understate semantic equivalence for `need`, service category, timeline, and location; these fields are marked for blinded manual review.
- All result artifacts contain synthetic inquiry/contact data and should remain in the project’s local evaluation directory.

## Verification and artifacts

- Offline full suite: **219 passed, 0 failed, 1 existing Starlette/HTTPX TestClient deprecation warning**.
- Ruff: **all checks passed**.
- Dataset validator and hash check: **passed**.
- Machine-readable results: `evaluation/results/` (per-case JSONL, metrics, comparison JSON/CSV, manifest, persistent request ledger).
- Human-readable report: `docs/evaluation_report.md`.
- Subtask reports: all eleven `15_01`–`15_11` reports completed retrospectively.
- Contract changes: none. Production prompts and workflow code were not changed for evaluation.

## Blocker and next action

Mandatory blocker: live provider quota/rate limit prevented evaluation of the same complete set by both prompts, including remaining classification, extraction, routing/safety, and deduplication cases. Resume only when quota is available, using the existing output and request ledger. Never reset the ledger; it preserves the 150-request cap. Step 16 is not ready because Step 15 remains incomplete.

## Post-evaluation safety correction (Step 13B)

The opt-out finding was subsequently investigated under Step 13B. The original production matcher missed a trailing standalone `STOP` in longer customer text because its standalone-token rule applied only to a whole-message token, and it lacked some explicit contact/message wording variants. The evaluator quarantine stopped the model call but did not prove production opt-out enforcement. The deterministic precheck was broadened and checked with independent positive/negative message examples, pending-retry and post-booking regressions. Corrected workflow revision: `1021fe45782411f32890894024cef39e5d7b0e190f1ef76b8fa3beb0a23174ce` (initial Step 15B revision: `b6dff1d706e358f50d00794819a4950c62f53f2f0491e047e19052a273235c57`). The frozen dataset hash remains unchanged. A separate offline audit has four rows (two explicit opt-out cases x two prompt tags), zero provider calls, and is not merged with the historical live run. Step 13B regression: 257 passed, 0 failed, one existing Starlette/HTTPX TestClient warning; Ruff passed. No live requests were made. The 22/150 request ledger and 128 remaining count are unchanged; live Step 15 remains partial.

## Step 15C resume checkpoint

- Readiness: frozen dataset hash, both prompt hashes, corrected workflow hash, .env key presence (value not displayed), persistent ledger, runner resume checks, and model-input leakage tests verified. No dataset, prompt, or domain contract changes.
- One bounded live pilot ran v1/HOT-01 with a single provider attempt in `evaluation/results/step15c_corrected_1021fe457824/`. It failed with sanitized `network` category and no HTTP status; this was a local network failure, not a returned quota response. No further live requests were made.
- Shared persistent budget is now **23/150**, leaving **127**. Quota availability is undetermined; the local network path was unavailable at pilot time.
- Corrected revision live coverage is one incomplete v1 case, zero completed; v2 zero. Corrected paired comparison is **n=0**. Historical paired report remains separately tied to pre-fix revision `a235651...`, HOT-01/HOT-02, **n=2**, with matching variant metrics; it is not presented as post-fix evidence.
- Historical results remain unchanged: v1 17 completed plus one incomplete among 18 attempted rows; v2 2/40 completed; 19 completed case/variant results overall. Their unequal metrics are descriptive only. Cost remains unavailable; `qualification_v1` remains default.
- Offline deterministic replay audit: **4/4** frozen DUP-01 through DUP-04 passed, zero provider calls. DUP-02/03 use evaluation-only identity fixtures. Separate opt-out audit: **4/4** deterministic rows, zero provider calls. These are not Gemini responses and are not merged into classification/extraction metrics.
- Representative historical failures: v1 underclassified HOT-01, HOT-04, and HOT-07 as WARM. Several WARM/COLD cases returned clarification or human review with no classification; WARM-07 was quarantined after the historical opt-out precheck miss. COLD-03 recorded a rate-limit retry and remained incomplete. HOT-08 had a transient provider failure followed by bounded recovery. The one corrected-revision pilot failed locally with a network error before receiving HTTP status.
- Regression after Step 15C: **257 passed, 0 failed**, one existing Starlette/HTTPX TestClient deprecation warning; Ruff passed. Mandatory blocker remains: fair, useful live completion of both variants awaits network/provider access. Step 16 is not ready.
