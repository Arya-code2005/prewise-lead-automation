# 11.2 — Approved message templates

**Status:** Complete. **Files:** `app/services/message_templates.py`, `tests/unit/test_message_templates.py`, `docs/routing_and_actions.md`.

Deterministic v1 renderers cover clarification (max two questions), HOT slot invitation, WARM personalized follow-up, optional COLD acknowledgement, and simulated booking confirmation. Personalization is limited to validated contact/qualification facts; unsafe or missing names are omitted. Invitation and confirmation identify simulation. No internal score/reason, pricing, discount, or outcome promise is rendered.

**Verification:** Template and end-to-end workflow tests passed; Ruff passed. **Fixes:** None beyond prior UTC-aware slot validation. **Assumptions:** English templates; default three-message cap is engineering-only pending business confirmation. **Limitations:** Small deterministic unsafe-text filter, not a full privacy guardrail. **Contract changes:** None. **Blockers:** None. **Next:** Step 12 reliability work.
