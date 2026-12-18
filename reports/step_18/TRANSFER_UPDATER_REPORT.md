# Single-script ZIP transfer updater

Status is COMPLETE for the requested Windows transfer helper. Default target is the existing `E:\Lead_Automation` checkout. No update was performed against that real laptop path during verification.

## Implementation

`Update-LeadAutomation.ps1` is standalone and requires Windows PowerShell, built-in .NET ZIP/SHA-256 support and Robocopy. ZIP defaults to `PrewiseLeadAutomation.zip` beside the script. `-ZipPath` and `-ProjectPath` can be supplied explicitly.

The script validates and extracts the ZIP into a short sibling staging folder, snapshots existing files, rejects conflicting evaluation evidence or regressing request budgets, takes a full unique sibling backup and verifies its directory/file hashes. It then overlays source, verifies incoming files and checks protected private configuration, environment folders, Git metadata and local data against their original hashes.

A project-specific exclusive lock prevents simultaneous updater runs. Invalid/protected ZIP entries, traversal, symbolic links, reparse points, duplicate Windows paths and filename normalization aliases are rejected. Ordinary `.git` directory checkouts are supported. Junctions and linked worktrees require manual review. Source copy failures trigger restoration of touched files and removal of newly added files/directories. An incomplete restore reports the retained backup for manual recovery.

The script preserves the existing private `.env`, `.venv`, `.venv-local`, other `venv` directories and `.git`. It installs no packages and performs no Git command or model call. Backup and copy operations are local. Backups and logs remain beside the target project. Temporary staging is removed only after its resolved parent/name are checked.

## Actual verification

- 18 dedicated transfer cases passed as part of the full suite. Cases cover protected-state/backup equality, unsafe ZIP names, symlinks/case collisions, backup failure, incomplete backup, partial-copy rollback, request-budget/reservation preservation, historical evidence conflicts, concurrency and long Git reference paths.
- Full suite in the copied-dependency environment passed 277 tests, zero failures, one existing warning, in 44.78 seconds.
- Full suite in the fresh-install environment passed 277 tests, zero failures, the same warning, in 43.98 seconds.
- Ruff passed.
- A real handover ZIP was applied to an isolated folder containing a copy of the current repository's Git metadata. All 996 Git metadata files remained byte-identical, private configuration/environment fixtures remained intact, and the compatible request ledger advanced from 23 to 52. Staging cleanup passed. Evidence is `transfer_zip_smoke.json`.

The real-ZIP test exposed legacy Windows path limits in temporary extraction and backup-file hashing. Short sibling staging and extended-path SHA-256 reads resolve those cases. A dedicated long-reference regression is included. Windows PowerShell lacked the `Get-FileHash` convenience command in the test environment, so the standalone script uses built-in .NET hashing.

## Files and continuity

New script and integration coverage are accompanied by the updated transfer guide, package allowlist and prepared staging list. The ZIP includes the updater, and a standalone script download is available. Domain contracts, prompts, labels, scoring rules, live results and the shared 52/150 request ledger are unchanged.

No commit, push, publication, submission or paid/external action was performed. Candidate actions are placing the ZIP and script together on the destination laptop, closing processes that write to the project, running the single command, then using `Setup.ps1 -SkipInstall` and `Start.ps1` after success.
