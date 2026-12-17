# Domain Contracts

All public data models are Pydantic v2 models in `app/domain/models.py`; unknown fields are forbidden. Enums are string enums in `app/domain/enums.py`.

## Enums

`LeadSource`: `INSTAGRAM`, `WEBSITE`. `LeadStatus`: `NEW`, `QUALIFYING`, `AWAITING_CLARIFICATION`, `SCORED`, `FOLLOW_UP_SENT`, `BOOKED`, `HANDED_OVER`, `CLOSED`, `OPTED_OUT`. Step 11 added `BOOKED` so a successful explicit simulated booking has an accurate terminal workflow state. `LeadScore`: `HOT`, `WARM`, `COLD`. `RouteType`: `BOOK_CONSULTATION`, `FOLLOW_UP`, `NURTURE`, `PARK`, `HUMAN_REVIEW`, `NO_ACTION`. `Urgency`: `IMMEDIATE`, `SHORT_TERM`, `LONG_TERM`, `UNKNOWN`. `SensitiveCategory`: `COMPLAINT`, `LEGAL_THREAT`, `ABUSE`, `HUMAN_REQUEST`, `NONE`. `ActionStatus`: `PENDING`, `SUCCESS`, `FAILED`, `SKIPPED`.

## Models

- `Contact`: optional nullable `name`, `email`, `phone`, `instagram_handle` strings.
- `NormalizedLead`: required UUID `lead_id`, `LeadSource` `source`, aware datetime `received_at`, non-empty string `message`; optional `source_event_id`; `contact` defaults to empty `Contact`; `metadata` defaults to a fresh dictionary.
- `Evidence`: required non-empty `field_name` and `source_text` strings.
- `Qualification` (LLM-facing strict output): nullable strings `need`, `service_category`, `budget_text`, `currency`, `timeline`, `company`, `company_size`, `location`, `language`; nullable Decimal `budget_amount` (non-negative); enum `urgency` defaults `UNKNOWN`; nullable boolean `decision_maker`; empty-list defaults for `evidence`, `missing_critical_fields`, `uncertainty_flags`; booleans `injection_suspected`, `opt_out_requested`, `consultation_requested` default false; `sensitive_category` defaults `NONE`. Unexpected fields, including score/route/status, are rejected.
- `ScoreResult`: required `LeadScore` score, integer `numeric_score` in 0..10, non-empty `reason` and `rubric_version`, float `confidence` in 0..1, string list `signals` default empty.
- `RoutingDecision`: UUID `lead_id`, `RouteType` route, non-empty reason, required boolean `requires_human_review`.
- `ActionResult`: UUID `action_id` and `lead_id`, `RouteType` `action_type`, `ActionStatus` status, non-empty `idempotency_key`, aware `created_at`; nullable `message`, `external_reference`, and `error` strings.

Unknown extracted information remains null; no default invents facts. JSON serialization uses Pydantic JSON mode, including string enum values and ISO timestamps. Qualification schema is generated at `schemas/qualification.schema.json`.

## Interfaces

In `app/domain/interfaces.py`:

- `LeadRepository.get_by_id(lead_id: UUID) -> NormalizedLead | None`; `find_by_contact(contact: Contact) -> list[NormalizedLead]`; `create(lead: NormalizedLead) -> NormalizedLead`; `update(lead: NormalizedLead) -> NormalizedLead`; `record_activity(lead_id: UUID, activity: dict[str, Any]) -> None`.
- `LLMClient.model_id -> str`; `extract(prompt_version: str, prompt: str, payload: dict[str, Any]) -> dict[str, Any]`; `token_usage -> dict[str, int] | None`; `latency_ms -> float | None`.
- `MessagingClient.send(message: str, recipient: str, idempotency_key: str) -> ActionResult`.
- `CalendarClient.available_slots(start: datetime, end: datetime) -> list[datetime]`; `book(lead_id: UUID, slot: datetime, idempotency_key: str) -> ActionResult`.

## Examples

```json
{"lead_id":"123e4567-e89b-12d3-a456-426614174000","source":"WEBSITE","received_at":"2026-01-01T12:00:00Z","contact":{},"message":"I need a website","metadata":{}}
```

```json
{"need":"website","budget_amount":null,"urgency":"UNKNOWN","evidence":[{"field_name":"need","source_text":"I need a website"}],"missing_critical_fields":[],"uncertainty_flags":[],"injection_suspected":false,"sensitive_category":"NONE","opt_out_requested":false,"consultation_requested":false}
```

## Assumptions and limitations

- `metadata` is an opaque JSON-compatible mapping; domain-specific metadata validation is deferred.
- Email and phone are accepted as source strings; format/normalization policy is deferred.
- Evidence is a representation of source support, not proof that extracted facts are correct.
- Timestamps require timezone awareness but are not normalized to UTC at validation.
- Protocol methods are synchronous and lightweight; async behavior can be introduced later with a documented contract change and regression tests.
- These contracts are frozen for downstream steps. Changes require a documented rationale and regression tests.
