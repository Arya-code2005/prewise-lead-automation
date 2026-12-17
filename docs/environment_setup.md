# Environment Setup

Required: Python 3.11 or 3.12 (prefer 3.12).

## Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python -m uvicorn app.main:app --reload
python -m pytest -v
python -m ruff check .
```

## Linux

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
python -m uvicorn app.main:app --reload
python -m pytest -v
python -m ruff check .
```

## Environment file

The application and `scripts/smoke_test_llm.py` load variables from the project-root `.env`. Process environment variables explicitly set in the current shell take precedence. The application does not create or overwrite `.env`; if it does not exist, copy the example once:

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

```sh
test -f .env || cp .env.example .env
```

The example defaults to `LLM_PROVIDER=fake`, so offline tests and local startup do not call Gemini. Set Gemini values in `.env` or explicitly in the shell only when you intend to run a live smoke test. `.env` is excluded by `.gitignore`.

The earlier package-index DNS issue was resolved in the user's local environment; it is not a current blocker recorded by this configuration guide.
