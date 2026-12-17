# Known Issues

- Non-blocking `StarletteDeprecationWarning` from Starlette's HTTPX TestClient integration appears during tests.
- Browser favicon request returns HTTP 404; no favicon route is part of Step 02.
- Adapter Protocols are synchronous by assumption and have no concrete implementations in this step.
- No known Step 02 validation defects remain; 17 tests pass and Ruff passes.
