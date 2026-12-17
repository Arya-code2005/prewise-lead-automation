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

Current blocker: package installation could not resolve `pypi.org` due to DNS/network failure. Resolve package index access before runtime verification; do not change the project Python target.
