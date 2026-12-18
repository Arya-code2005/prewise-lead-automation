# Qualification prompt pack

| Artifact | Purpose |
| --- | --- |
| `qualification_v1.txt` | Default extraction prompt with explicit output fields, unknown-value handling and untrusted-input instructions. |
| `qualification_v2.txt` | Comparison variant emphasizing preservation of earlier qualification facts and evidence-supported customer corrections. |
| `../schemas/qualification.schema.json` | Version-controlled JSON Schema generated from the Pydantic `Qualification` contract. |
| `../app/services/message_templates.py` | Approved outbound templates and allowed personalization. |

Gemini receives the versioned qualification prompt through `systemInstruction` and the lead payload through a separate user message. The payload includes untrusted customer text and applicable prior context. Evaluation labels, rationale and identity setup fixtures stay outside model input.

The extractor validates output with Pydantic, rejects extra fields, and applies bounded repair/retry. Unknown facts remain null. Sensitive cases and explicit opt-outs are checked before extraction. If extraction fails, the workflow records the failure and routes or defers work through existing recovery controls.

The model returns extraction and evidence. Python computes the 10-point score, confidence, state transitions, route and outbound eligibility. Prompts have no authority to grant discounts, override a message cap or select a meeting slot. Templates use validated facts and simulated calendar data. No generative follow-up prompt is executed.

Both prompt files are frozen for the current evaluation. V2 differs from v1 in its treatment of conversation history and has weaker explicit coverage of some fields, including `missing_critical_fields`. Compare observed outputs before choosing a default. The production default remains `qualification_v1`.

Prompt hashes, dataset hash, workflow revision, model and run settings are recorded in each evaluation run manifest. See [evaluation methodology](../docs/evaluation_methodology.md) and [evaluation report](../docs/evaluation_report.md).
