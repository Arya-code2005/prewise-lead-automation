# Known Issues

- A non-blocking `StarletteDeprecationWarning` is reported during HTTPX TestClient use.
- A browser favicon request returns HTTP 404; the application does not currently define a favicon route.
- Python/dependency/network blockers previously observed in the Codex environment are resolved on the user's local computer (Python 3.12.10 and dependencies installed).
- User reports runtime and lint checks pass. Codex has not independently executed them in this checkpoint.
