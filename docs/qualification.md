# Qualification and clarification workflow

## Workflow

`QualificationWorkflowService.process_event(event_id)` resolves the captured webhook to its CRM lead, normalizes the event, and claims it with a conditional processing-status update. It commits the claim and any transition to `QUALIFYING` before calling the configured `QualificationExtractionService`. The provider call runs with no database session or write transaction open.

After extraction, the service opens a new transaction and re-reads the event, lead status, and opt-out flag. Results are discarded if the event claim changed, or the lead became opted out, closed, handed over, or otherwise left `QUALIFYING`. A successful result is Pydantic validated, saved to the lead qualification/evidence fields, and recorded with model/prompt/token/latency metadata in an audit record. An activity snapshot retains both the previous and new qualification to preserve history. Each transaction commits or rolls back status and activity changes together.

Complete leads remain `QUALIFYING` for Step 10. No score, route, message, or booking is created here. Clarification questions are returned as an action for a later delivery step and are stored in activity history; no delivery integration is called.

## Completeness policy

Completeness is deterministic and does not trust the model's `missing_critical_fields` list. The following fields are treated as critical by this engineering assumption, not as an official Prewise policy:

1. **Need:** nonblank `need`.
2. **Budget:** either `budget_amount` or nonblank `budget_text`.
3. **Timeline:** nonblank `timeline`.
4. **Decision-maker:** `decision_maker` is explicitly `true` or `false`.

`null`, blank strings, and common unknown placeholders count as missing. Optional fields do not block completeness. The deterministic list replaces the model-provided list. Unknown information remains null.

## Clarification questions and limit

Approved fixed templates are prioritized in this order: need, budget, timeline, decision-maker. At most two questions are returned per round. Previously asked fields are recorded in activity metadata and are not asked again. Templates do not state prices, service guarantees, or delivery promises. They are English-only; the original multilingual inquiry and extracted language are preserved without translation.

The default limit is two clarification rounds and can be configured with `QUALIFICATION_MAX_CLARIFICATION_ROUNDS` or the service constructor. At the limit, questions stop, missing fields remain recorded, and the lead stays `QUALIFYING` for conservative Step 10 scoring. A zero limit disables clarification questions.

## Customer response and correction handling

A later captured event that resolves to a lead in `AWAITING_CLARIFICATION` transitions the lead to `QUALIFYING` and runs extraction with the prior qualification as context. The default prompt remains `qualification_v1`; context-specific preservation instructions are appended at runtime. `qualification_v2` is reserved for Step 15 evaluation. Existing known values are preserved when the new extraction returns null. A changed value replaces the old value only when new evidence identifies that field; evidence for the corrected fact is retained. Activity history keeps the earlier qualification snapshot.

No-response closure is explicit through `expire_no_response(lead_id)`. It transitions `AWAITING_CLARIFICATION` to `QUALIFYING`, records still-missing fields, and marks the pending event. No background scheduler is included.

## Safety and failure behavior

Deterministic text checks run before normal extraction for opt-out phrases, prompt-injection patterns, explicit human requests, complaints, legal threats, and a narrow abusive-language list. Opt-out transitions to `OPTED_OUT` and sets the opt-out flag. Sensitive or suspected-injection inquiries transition to `HANDED_OVER`; customer instructions are never executed. Validated model safety flags receive the same conservative handling.

If structured extraction fails, no qualification is fabricated. The lead is handed over for human review and the event stores only a sanitized error code. Existing opted-out, closed, and handed-over leads are skipped without reactivation. Status changes, activity, qualification, and audit records are written in caller-owned transactions.

## State transitions

| Situation | Transition/outcome |
|---|---|
| New lead begins extraction | `NEW -> QUALIFYING` |
| Clarification reply arrives | `AWAITING_CLARIFICATION -> QUALIFYING` |
| Missing critical information with questions available | `QUALIFYING -> AWAITING_CLARIFICATION` |
| Complete qualification or exhausted/no-response window | Remains `QUALIFYING` for Step 10 |
| Opt-out | Eligible state `-> OPTED_OUT` |
| Sensitive request, suspected injection, or extraction failure | Eligible state `-> HANDED_OVER` |
| Existing `CLOSED`, `HANDED_OVER`, or `OPTED_OUT` lead | No reactivation |

## Assumptions and limitations

- The completeness fields, phrases, questions, and two-round default are engineering assumptions pending business approval.
- Deterministic safety phrase matching is basic and is not the comprehensive privacy/guardrail system planned for Step 13.
- English-only clarification templates may be unsuitable for some inquiries; source content is retained.
- SQLite concurrent-writer behavior is limited. The event claim is conditional, but simultaneous-writer guarantees are not claimed.
- A process that terminates after persisting `QUALIFICATION_IN_PROGRESS` requires explicit operational recovery; no scheduler/reaper is implemented.
- Live Gemini verification was not run; provider behavior remains subject to Step 08's documented limitation.
