# Environment Setup

Required: Python 3.11 or 3.12 (prefer 3.12).

For a new Windows teammate, use the [beginner guide](beginner_setup.md), root `Setup.ps1` installer and `Start.ps1` demonstration. The guided path chooses a working environment and preserves existing private configuration. The manual commands below remain available.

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

Fresh installation, `pip check`, 259 tests and clean-source demonstration passed on Python 3.12.16 in this continuation. The transferred environment also passed 259 tests. Python 3.11 remains a declared target without a fresh 3.11 run. The installed package list is `reports/step_17/fresh_environment_packages.txt`.

The original laptop uses `E:\Lead_Automation`; this checkout uses `F:\lead automation`. See [return instructions](return_to_original_laptop.md) before transferring the project. Source-relative configuration and the guided entry points avoid drive-letter substitutions. Local virtual environments are excluded from the reviewed publication scope.
