# Assignment requirements traceability

Statuses describe the demonstrated prototype and current evidence. Public release and application submission remain separate candidate actions. Historical incremental tracking is preserved in `reports/requirements_traceability_before_continuation.md`.

| Requirement | Implementation / artifact | Evidence | Status and limitation |
| --- | --- | --- | --- |
| Two source formats and common normalization | `app/capture`, FastAPI endpoints | Normalization/capture tests; actual HTTP verification | Satisfied for simulated sources. |
| Schema-validated LLM extraction and repair | Qualification schema, provider adapters, extraction service | Gemini mocks/repair tests and partial real Gemini run | Satisfied implementation; live coverage partial. |
| CRM fields, history, owner, timestamps | ORM/repositories/domain models | Persistence tests and demo snapshots | Satisfied storage; owner may be unassigned. |
| Valid status transitions in code | Domain state machine and transition service | Unit/integration transition tests | Satisfied within tested paths. |
| Deduplication across channels | Exact identity resolution | Identity tests and 4/4 audit | Satisfied at normalized-identity boundary; raw Instagram shared contact needs adapter support. |
| Repeated webhook/action protection | Source/external-ID constraint and action ledger | Replay/action/booking tests | Satisfied with stable source IDs; ID-less captures may create extra event history. |
| H/W/C score, reason, confidence and signals | Deterministic scorer/rubric | Scoring tests and saved live qualifications | Partially satisfied end-to-end; pending clarification can have no score yet. |
| Missing fields, clarification and no response | Qualification workflow and explicit expiry | Clarification tests and full offline AMB-05 execution | Satisfied operator-driven path; no scheduler. |
| HOT booking conversation | Invitation, offered slots, explicit selection | Demo integration and guided booking | Satisfied with simulated calendar. |
| WARM personalized follow-up | Approved templates and action service | WARM demo and tests | Satisfied with simulated delivery. |
| COLD nurture or park | Default PARK route | COLD demo and routing tests | Satisfied; nurture is optional/disabled by default. |
| Low confidence / sensitive human handover | Safety gates, routing, review records | Privacy/routing/recovery tests | Satisfied tested review path; staffing is external. |
| LLM, CRM and delivery failures | Classified bounded retries, error queue, HTTP 503 | Failure injection/recovery tests | Satisfied prototype; unavailable DB cannot store its own errors. |
| Message cap and opt-out | Shared action checks and Step 13B policy | Positive/negative safety matrix, pending retry and booking tests | Satisfied tested cases; phrase detection is heuristic. |
| Audit input/output/decision/model/prompt | Masked audit and metadata | Redaction/privacy tests and persisted demo | Satisfied prototype; audit store is local and mutable. |
| Injection resistance and constrained outbound content | Precheck, system/user separation, strict schema, templates | Adversarial demo and guardrail tests | Satisfied tested cases; general protection is limited. |
| Synthetic data and environment credentials | Fixtures/dataset and `.env` configuration | Pattern scan, example-domain review, ignore checks | Satisfied reviewed scope; no exhaustive privacy proof. |
| 30+ labeled synthetic leads, repeatable whole-workflow harness | Frozen 40-case dataset and evaluation runner | Validator, 80 offline executions | Satisfied harness/data; real live run partial. |
| Confusion matrix and per-class precision/recall | Metrics/reporting and evaluation report | Paired and full attempted-case JSON | Satisfied reporting on observed cases; COLD live evidence unavailable in corrected subset. |
| HOT recall, extraction/routing/dedup, latency/cost | Metrics and cost-component assumptions | Live report plus separate deterministic audits | Partial complete-dataset evidence; observed HOT recall is 5/8. |
| Same-case prompt/model comparison | Frozen v1/v2, same model/settings/rules | 13 matched completed cases | Partial, with no definitive winner. |
| Failure analysis | Current evaluation report and historical records | Saved failed cases, scorer replay, regression | Satisfied measured analysis; frozen rules retained. |
| Clear README and workflow diagram | README and `docs/workflow_diagram.md` | Link review and actual command checks | Prepared. |
| Versioned prompt pack and schemas | `prompts/README.md`, frozen prompts and schema | Hash preservation and schema checks | Prepared and preserved. |
| One-page rubric | Markdown and `docs/scoring_rubric.pdf` | One rendered page | Prepared; engineering assumptions stated. |
| Mini PRD, 1–2 pages | Markdown and `docs/mini_prd.pdf` | Two rendered pages | Prepared. |
| Reflection, half page, AI disclosure | Markdown/PDF and disclosure draft | Approximately 240 words; visual check | Prepared draft; candidate confirmation required. |
| Setup usable by a junior | Root setup/start scripts and beginner guide | Executed setup/demo and clean install | Prepared and verified on Windows/Python 3.12. |
| Public GitHub repository | Reviewed staging/publication instructions | Final checklist | Not satisfied yet; candidate publication outstanding. |
| 3–5 minute demo video | Verified demo, narration and recording guide | Scenario tests and rehearsal commands | Prepared; actual recording/upload outstanding. |
| Official submission | Candidate checklist | Original form URL unavailable | Not satisfied; manual submission outstanding. |

The final QA and evidence paths are indexed in [the final report](../reports/PROJECT_FINAL_REPORT.md). [Known issues](known_issues.md) and [bug status](bug_status.md) describe current limits.
