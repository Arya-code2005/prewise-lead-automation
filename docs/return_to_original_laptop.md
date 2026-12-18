# Return to the original laptop

The original project location is `E:\Lead_Automation`. This continuation ran in `F:\lead automation`. Project configuration and commands use paths relative to the repository, so returning the source requires no drive-letter substitutions.

Include `.gitattributes` when transferring or publishing the source. It prevents automatic newline conversion on byte-hashed prompts, datasets, evaluation artifacts and revision sources. Newline conversion can otherwise invalidate a frozen hash even when visible text looks identical.

## Single-script transfer

Put `Update-LeadAutomation.ps1` and `PrewiseLeadAutomation.zip` together on the destination laptop, for example in `E:\PrewiseTransfer`. Close the app server and other processes that write to the project. Run the command below in PowerShell. The default target is the existing `E:\Lead_Automation` checkout.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File 'E:\PrewiseTransfer\Update-LeadAutomation.ps1'
```

An explicit ZIP path is also supported.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File 'E:\PrewiseTransfer\Update-LeadAutomation.ps1' -ZipPath 'E:\PrewiseTransfer\PrewiseLeadAutomation.zip'
```

The script validates ZIP paths, takes a full sibling backup including private configuration and Git metadata, verifies that backup against content hashes, then overlays source files. Existing `.env` variants, `.venv`, `.venv-local`, `venv`, `.git` and local `data` are protected and checked after copying. Backup and copy errors stop the operation. A copy failure triggers restoration of touched source files from the verified backup and removal of newly added files/directories. A restore failure is reported with the retained backup location.

The script installs no dependencies and runs no Git mutation, model call, publication or submission. It retains the backup and log. Junctions/symbolic links, protected ZIP entries, path traversal, conflicting historical evaluation files and a regressing/divergent request ledger require review and stop before source updates. Ordinary Git checkouts with a `.git` directory are supported. Run an older/different archive only after resolving those conflicts.

After `Update passed`, the printed commands verify setup with `-SkipInstall` and start the offline demo. Use the complete command references below for tests.

Back up the existing original-laptop project folder, then copy the updated source, prompts, schemas, synthetic evaluation evidence, reports and documentation into it. The original checkout retains its own `.git`, private `.env` and working `.venv`. Review existing changes before overlaying source files.

For the prepared handover ZIP, extract into a temporary folder first, then copy its updated source files into the existing `E:\Lead_Automation` checkout after reviewing the diff. The ZIP excludes Git metadata, private configuration and environments. The original laptop retains its existing `.git`, `.env` and working `.venv`. The committed checkpoint remains `efb1e04`.

`.venv-local` is an ignored environment for this laptop. It uses Python 3.12.16 and references dependency packages from the transferred `.venv` through relative local `.pth` entries. Omit `.venv-local`, caches and demo databases from the return transfer. The transferred `.venv/pyvenv.cfg` still records the original Python 3.12.10 path under `C:\Users\Asus` and the original `E:\Lead_Automation` command.

On the original laptop, run these commands from the original location.

```powershell
Set-Location 'E:\Lead_Automation'
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe evaluation\validate_dataset.py
.\.venv\Scripts\python.exe -m scripts.demo --scenario all
```

If that environment cannot start, create a fresh Python 3.12 environment in a new directory, install the project and verify it before replacing the old environment. Windows virtual environments contain interpreter and launcher paths and should be recreated when their interpreter or installation location changes.

The private `.env` may contain environment-specific database paths. Confirm `DATABASE_URL` locally and use `sqlite:///./data/leads.db` for the standard relative database. The project loads `.env` relative to source. Explicit process variables take precedence. Historical reports and original PDFs preserve their recorded paths as provenance.
