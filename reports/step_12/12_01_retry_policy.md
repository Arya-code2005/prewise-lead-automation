# 12.1 Retry policy

- **Status:** Implemented; retrospective verification.
- **Files:** `app/services/retry_policy.py`, LLM adapter/extraction and recovery tests.
- **Implementation:** Classified known transient/permanent failures; bounded full-jitter backoff, injectable sleep/random, Retry-After handling, deferred long waits.
- **Verification:** Full suite: 190 passed, 0 failed; Ruff passed.
- **Bugs/fixes:** Preserved the existing provider error code while recording failure category separately.
- **Assumptions:** Maximum three attempts; 1s initial and 30s cap; configured attempts capped at three.
- **Limitations:** No background scheduler; long waits require operator recovery.
- **Contract changes:** No domain contract change; additive recovery metadata only.
- **Blockers:** None for this step; business confirmation of defaults remains open.
