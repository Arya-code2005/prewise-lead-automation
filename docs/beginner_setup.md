# Windows setup for a new teammate

This guide runs an offline demonstration on a Windows computer. It needs Python 3.12 or 3.11, internet for the first dependency installation, and a copy of the project source. The demo uses synthetic data and creates simulated messages and meetings. A Gemini key is optional for intentional live evaluation.

## First setup

1. Install Python 3.12 from the official Python installer if it is unavailable. Enable the Python launcher in the installer. Reopen PowerShell after installation.
2. Extract or clone the project into a folder you can write to. Copying a project between laptops requires recreating its virtual environment on the destination. Keep private configuration outside a shared source archive.
3. Open that project folder in File Explorer. Enter `powershell` in its address bar and press Enter.
4. Run the setup command below and wait for “Setup passed”. The script chooses a working project interpreter or creates an environment, installs dependencies, checks imports and validates the dataset. It copies the fake-provider example configuration only if `.env` is absent.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\Setup.ps1
```

This execution-policy option applies only to the launched PowerShell process. Inspect local scripts before running them. The installer runs within the project folder and uses no administrator privileges.

## Run the demonstration

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\Start.ps1
```

The table shows each lead's score, route, status and replay result. It includes HOT, WARM, COLD, adversarial, opt-out and failure/recovery cases. Choose an offered slot number to represent the customer's explicit selection. A completed simulated booking shows BOOKED. Press Enter at the slot prompt to finish with the invitation alone.

For an unattended smoke check, use `-NonInteractive`. Each run creates a new isolated database and a `summary.json` file under `data/demo`. Scores and actions are computed by the existing application from disclosed fake extraction fixtures.

## Open the API

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\Start.ps1 -Mode Api
```

Open [Swagger UI](http://127.0.0.1:8000/docs) in your browser. Website and Instagram endpoints capture events and resolve CRM identities. The [README](../README.md) explains how the separate workflow command processes a captured event. Stop the server with Ctrl+C.

## Check the installation

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\Start.ps1 -Mode Tests
```

Success means pytest and Ruff pass. The latest Windows suite has 277 passing tests, including 18 transfer-helper cases, with one existing warning. A different count after later changes should be recorded with its actual command and result.

## Troubleshooting

| What happened | What to do |
| --- | --- |
| Python is missing or only 3.13+ is installed | Install Python 3.12 alongside it. Setup can also accept `-PythonExecutable 'C:\path\to\Python312\python.exe'`. |
| A copied `.venv` cannot launch | Setup uses `.venv-local` while retaining the copied environment. Virtual environments contain machine-specific interpreter paths. |
| `.venv-local` also fails | Keep a backup, move that local environment out of the project using File Explorer, then rerun setup. Source, prompts and reports stay in place. |
| Dependency installation fails | Check internet access and retry setup. For a proxy-managed network, use its approved Python configuration. |
| Port 8000 is already occupied | Stop the other local server or use the manual uvicorn command in README with a different port. |
| The demo works but live Gemini fails | Offline setup is verified independently. Live evaluation needs private credentials and provider quota. Keep the saved request ledger. |
| API capture returned a receipt but no message appeared | Capture and workflow processing are separate entry points. Follow the processing command in README. |

When handing the project to another person, include source, tests, prompts, schemas, documentation and synthetic evaluation evidence. Omit `.env`, virtual environments, caches and demo databases. Review the [submission checklist](final_submission_checklist.md).


## Environment configuration

The app loads the project-root .env. Explicit process environment variables take precedence.
Copy .env.example to .env only if .env does not already exist. Keep credentials private.
The default is offline. To make Live AI Qualification available, configure LLM_PROVIDER=gemini,
LLM_MODEL and LLM_API_KEY privately. The browser asks for consent for each live request and
uses the persistent request budget. Offline Demo never calls Gemini. See [browser demo](browser_demo.md).

## Linux setup

From the project root, with Python 3.12 installed

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
test -f .env || cp .env.example .env
python evaluation/validate_dataset.py
python -m pytest -q
python -m ruff check .
python -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

Open [the local dashboard](http://127.0.0.1:8001/demo). Stop the server with Ctrl+C.
