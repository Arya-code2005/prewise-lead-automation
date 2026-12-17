# Lead Capture API

These are simulated Instagram and website channel contracts, not guaranteed Meta production webhook formats.

## Endpoints

`POST /api/v1/webhooks/instagram` accepts `external_event_id?`, required `sender_id`, optional username/name, required `message` (1–10,000 characters), and optional timestamp. `POST /api/v1/webhooks/website` accepts optional submission ID, contact/company/location/service fields, required message, and optional timestamp. Unknown fields, invalid types, blank messages and oversized strings receive FastAPI 422 responses. Missing external IDs are supported.

Example Instagram request:
```json
{"external_event_id":"ig-demo-001","sender_id":"synthetic-user-01","instagram_username":"demo_customer","sender_name":"Alex Example","message":"I am interested in a website consultation."}
```
Website request fields include `name`, `email`, `phone`, `company`, `location`, `service_interest`, and `message`.

Successful response (HTTP 202):
```json
{"event_id":"<internal-event-id>","source":"instagram","status":"received"}
```

## Persistence and errors

The service persists the raw channel payload (validated fields only) in `webhook_events.payload_json`, with source, optional external ID, generated internal UUID, `RECEIVED` status, and server UTC receipt time. It does not create a CRM lead, qualify, score, or dispatch actions. A database uniqueness conflict returns 409 with a generic message; SQLAlchemy persistence failures return 503 without SQL details. Payload storage was added by an additive SQLite migration that retains existing rows and supplies `{}` for old records. Initialization is repeatable.

## Limitations

These endpoints simulate inbound channels; production signature/authentication verification and provider-specific formats are not implemented. External event conflict returns 409; replay processing/deduplication remains Step 07.
