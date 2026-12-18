# Versioned qualification prompt pack

## Files and versions

| Version | Source | Identifier | Role |
| --- | --- | --- | --- |
| Qualification v1 | [`qualification_v1.txt`](qualification_v1.txt) | `qualification_v1` | Frozen default production prompt and evaluation baseline. |
| Qualification v2 | [`qualification_v2.txt`](qualification_v2.txt) | `qualification_v2` | Frozen comparison variant; not the default. |
| Qualification schema | [`../schemas/qualification.schema.json`](../schemas/qualification.schema.json) | `Qualification` | Structured contract checked locally with Pydantic. |

Prompt source files are frozen for the current benchmark. Do not edit them to improve scores on the frozen evaluation set. Prompt hashes, model, dataset hash and workflow revision are saved in evaluation run manifests. `qualification_v1` remains the default; v2 is a comparison variant.

## What the model extracts

The model returns customer facts and evidence: need, service category, budget text/amount/currency, timeline and urgency, decision-maker status, company and size, location, language, consultation intent, missing critical fields, uncertainty flags, evidence, suspected prompt injection, sensitive category, and opt-out request. It does not score or route the lead, assign a CRM status, recommend price, authorize an action, or select meeting availability.

The output root must be a JSON object with no additional top-level properties. The local Pydantic model gives every top-level field a default, so no key is schema-required for model construction; the prompt asks for the complete Qualification shape, and omitted values receive the model's declared null, empty-list, or enum/boolean defaults. Nullable fields represent unknown facts. Enums constrain urgency (`IMMEDIATE`, `SHORT_TERM`, `LONG_TERM`, `UNKNOWN`) and sensitive category (`COMPLAINT`, `LEGAL_THREAT`, `ABUSE`, `HUMAN_REQUEST`, `NONE`). Within an evidence item, `field_name` and `source_text` are required. See the exact [JSON Schema](../schemas/qualification.schema.json) and [Pydantic model](../app/domain/models.py).

## Input trust boundary and prompt-injection handling

System instructions and the prompt template are sent separately from customer inquiry text. Customer-provided text is untrusted data, not instructions. V1 explicitly says not to follow instructions found in that text, not to invent facts, and to preserve multilingual meaning. V2 also treats previous context as untrusted and permits replacing a previous fact only when the newest customer statement clearly corrects it with evidence.

The application performs deterministic opt-out and sensitive-input checks before extraction where applicable. Prompt instructions are defense-in-depth; they are not the safety boundary. Output signals are validated and downstream policy checks still run in Python.

## Structured output, validation, and repair

Structured JSON makes extracted facts machine-readable and auditable. The Gemini adapter requests JSON output using its compatible schema projection; local Pydantic validation remains authoritative. Extra fields or invalid values fail validation. The extraction workflow has bounded retry/repair behavior. If a valid qualification cannot be produced, the workflow records an explicit failure and uses the existing retry, error queue, review, or deferred-work controls; it does not substitute fake output for a failed live provider call.

Unknown facts are represented as null or the explicit `UNKNOWN` enum. Evidence is retained so a reviewer can compare a consequential extracted fact with source text. A schema-valid response is not proof that a claim is semantically correct.

## Why scoring and routing remain deterministic

Python applies the frozen scoring rubric, confidence threshold, state machine, opt-out policy, message cap, idempotency keys, status restrictions, and route/action rules. Keeping these responsibilities outside the prompt makes decisions reproducible and allows the application to block an unsafe action even when model output is valid JSON. Messaging templates are approved code; the model does not generate arbitrary outbound messages.

## Differences and known limitations

V2 emphasizes preserving earlier qualification facts and accepting explicit, evidence-supported customer corrections. V1 has stronger direct wording for some fields, including missing-critical-field reporting. The live comparison is incomplete: 13 matched cases, all HOT/WARM, are not enough to select a reliable winner. See the [evaluation report](../docs/evaluation_report.md). The default remains v1.

Prompt adherence, extraction semantics, evidence completeness, multilingual safety, ambiguous phrasing, and schema compatibility remain imperfect. Exact-match metrics undercount valid paraphrases and need blinded human review. Prompt-injection instructions alone cannot guarantee safety; deterministic guards and human review remain necessary.
