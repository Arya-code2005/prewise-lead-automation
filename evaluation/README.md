# Step 14 synthetic evaluation dataset

`datasets/lead_cases_v1.jsonl` is the frozen 40-case v1 synthetic dataset. Each row separates `input`, optional workflow-only setup, and manually assigned `expected` annotations. Labels and rationales were independently authored from project documentation; they were not produced by an LLM client or application scoring/routing engine.

The first 36 rows are independent inquiries. The final four are multi-event replay/deduplication scenarios. Dataset categories are scenario-design categories, so they do not always match the expected classification. Labels are rubric-based synthetic annotations, not observed conversion outcomes.

Validate offline with:

```powershell
.\.venv\Scripts\python.exe evaluation\validate_dataset.py
.\.venv\Scripts\python.exe -m pytest -q tests\unit\test_evaluation_dataset.py
```

The SHA-256 is recorded in `datasets/dataset_manifest_v1.json`. Recompute it from the exact JSONL bytes; any annotation edit requires a new reviewed hash and manifest update. The Step 15 model-input projection is `record["input"]`; do not include `expected`, rationales, or `workflow_setup` in an LLM prompt. Workflow fixtures in DUP-02/03 model normalized identities at the CRM boundary; Instagram's raw capture schema does not accept email or phone. No production capability is implied.

No live Gemini call or model evaluation is part of Step 14. Treat the JSONL and manifest as frozen artifacts; any changes require review and a new hash.
