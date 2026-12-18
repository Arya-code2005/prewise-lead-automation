import json
import shutil
import stat
import subprocess
import tempfile
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
UPDATER = ROOT / "Update-LeadAutomation.ps1"
pytestmark = pytest.mark.skipif(
    shutil.which("powershell") is None, reason="Windows PowerShell needed"
)


def files_under(folder):
    return {
        path.relative_to(folder).as_posix(): path.read_bytes()
        for path in folder.rglob("*")
        if path.is_file()
    }


@pytest.fixture
def transfer_case():
    base = ROOT / "data" / "demo"
    base.mkdir(parents=True, exist_ok=True)
    case = Path(tempfile.mkdtemp(prefix="transfer_", dir=base))
    project = case / "Original Project"
    original = {
        ".env": b"LLM_API_KEY=synthetic-transfer-secret\n",
        ".venv/pyvenv.cfg": b"original Python environment\n",
        ".venv/Lib/site-packages/preserved.txt": b"original dependencies\n",
        ".venv-local/pyvenv.cfg": b"existing second environment\n",
        ".git/HEAD": b"ref: refs/heads/main\n",
        ".git/refs/heads/main": b"original-history-checkpoint\n",
        ".git/objects/ab/history": b"synthetic original object bytes\n",
        ".git/index": b"preserved uncommitted index bytes\n",
        "data/leads.db": b"original local CRM database\n",
        "app/main.py": b"original source\n",
        "notes.txt": b"keep this user file\n",
    }
    for name, content in original.items():
        path = project / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    payload = {
        "Setup.ps1": b"# fixture setup\n",
        "Start.ps1": b"# fixture start\n",
        "pyproject.toml": b"# fixture project\n",
        "app/main.py": b"updated source\n",
        "docs/new_guide.md": b"new guide\n",
    }
    try:
        yield case, project, payload, original
    finally:
        resolved = case.resolve()
        assert resolved.is_relative_to(base.resolve())
        assert resolved.name.startswith("transfer_")
        shutil.rmtree("\\\\?\\" + str(resolved))


def make_archive(case, payload, extras=None):
    archive = case / "PrewiseLeadAutomation.zip"
    with zipfile.ZipFile(archive, "w") as bundle:
        for name, value in payload.items():
            bundle.writestr("PrewiseLeadAutomation/" + name, value)
        for name, value in (extras or {}).items():
            bundle.writestr(name, value)
    return archive


def run_update(project, archive, wrapper=None):
    if wrapper:
        def quote(path):
            return "'" + str(path).replace("'", "''") + "'"

        command = (
            wrapper + "\n& " + quote(UPDATER) + " -ZipPath " + quote(archive)
            + " -ProjectPath " + quote(project) + "\nexit $LASTEXITCODE"
        )
        arguments = ["-Command", command]
    else:
        arguments = ["-File", str(UPDATER), "-ZipPath", str(archive), "-ProjectPath", str(project)]
    return subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", *arguments],
        capture_output=True, text=True, timeout=60,
    )


def test_update_backs_up_every_file_and_preserves_private_git_environment_and_data(transfer_case):
    case, project, payload, original = transfer_case
    archive = make_archive(case, payload)
    completed = run_update(project, archive)
    assert completed.returncode == 0, completed.stdout + completed.stderr
    assert "Update passed" in completed.stdout
    assert "synthetic-transfer-secret" not in completed.stdout + completed.stderr
    backups = [path for path in case.glob("Original Project_backup_*") if path.is_dir()]
    assert len(backups) == 1
    assert files_under(backups[0]) == original
    updated = files_under(project)
    assert updated == {**original, **payload}


@pytest.mark.parametrize(
    "entry",
    [
        "PrewiseLeadAutomation/.env",
        "PrewiseLeadAutomation/.ENV.LOCAL",
        "PrewiseLeadAutomation/.git/config",
        "PrewiseLeadAutomation/.venv/replacement.txt",
        "PrewiseLeadAutomation/.git./config",
        "PrewiseLeadAutomation/.env ",
        "PrewiseLeadAutomation/../../escaped.txt",
        "PrewiseLeadAutomation/C:/escaped.txt",
    ],
)
def test_unsafe_zip_is_rejected_before_target_changes(transfer_case, entry):
    case, project, payload, original = transfer_case
    archive = make_archive(case, payload, {entry: b"rejected fixture"})
    result = run_update(project, archive)
    assert result.returncode == 1
    assert files_under(project) == original
    assert not list(case.glob("Original Project_backup_*"))


def test_zip_symlink_and_case_collisions_are_rejected(transfer_case):
    case, project, payload, original = transfer_case
    archive = make_archive(case, payload)
    with zipfile.ZipFile(archive, "a") as bundle:
        link = zipfile.ZipInfo("PrewiseLeadAutomation/app/link")
        link.create_system = 3
        link.external_attr = (stat.S_IFLNK | 0o777) << 16
        bundle.writestr(link, "outside-target")
    assert run_update(project, archive).returncode == 1
    assert files_under(project) == original
    archive = make_archive(case, payload, {"PrewiseLeadAutomation/app/MAIN.py": b"collision"})
    assert run_update(project, archive).returncode == 1
    assert files_under(project) == original


def test_backup_failure_stops_before_overwriting_source(transfer_case):
    case, project, payload, original = transfer_case
    result = run_update(
        project, make_archive(case, payload), "function robocopy { $global:LASTEXITCODE = 8 }"
    )
    assert result.returncode == 1
    assert "Backup failed" in result.stdout
    assert files_under(project) == original


def test_partial_copy_failure_rolls_back_changed_and_added_files(transfer_case):
    case, project, payload, original = transfer_case
    payload["z_failure.txt"] = b"simulated failed copy"
    wrapper = """
function Copy-Item {
    param([string]$LiteralPath, [string]$Destination, [switch]$Force)
    if ($LiteralPath -like '*._pw_update_*z_failure.txt') {
        throw 'Synthetic copy failure'
    }
    Microsoft.PowerShell.Management\\Copy-Item @PSBoundParameters
}
"""
    result = run_update(project, make_archive(case, payload), wrapper)
    assert result.returncode == 1
    assert "Original project restored" in result.stdout
    assert files_under(project) == original
    assert not (project / "docs").exists()


@pytest.mark.parametrize("incoming_count, message", [(52, "budget"), (53, "reservations")])
def test_existing_request_budget_and_reservations_cannot_be_reduced(
    transfer_case, incoming_count, message
):
    case, project, payload, original = transfer_case
    relative = "evaluation/results/request_ledger.json"
    before = {"maximum": 150, "requests_used": 53, "requests": [
        {"variant": "v1", "case_id": "HOT-01", "reserved_at_utc": "synthetic-old-time"}
    ]}
    incoming = {"maximum": 150, "requests_used": incoming_count, "requests": []}
    path = project / relative
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(before))
    original[relative] = path.read_bytes()
    payload[relative] = json.dumps(incoming).encode()
    result = run_update(project, make_archive(case, payload))
    assert result.returncode == 1
    assert message in result.stdout
    assert files_under(project) == original


def test_conflicting_historical_evaluation_is_preserved(transfer_case):
    case, project, payload, original = transfer_case
    relative = "evaluation/results/existing.jsonl"
    target = project / relative
    target.parent.mkdir(parents=True)
    target.write_bytes(b"original saved evidence\n")
    original[relative] = target.read_bytes()
    payload[relative] = b"different saved evidence\n"
    result = run_update(project, make_archive(case, payload))
    assert result.returncode == 1
    assert "evaluation artifact differs" in result.stdout
    assert files_under(project) == original


def test_incomplete_backup_is_rejected_even_with_success_exit_code(transfer_case):
    case, project, payload, original = transfer_case
    wrapper = """
function robocopy {
    [System.IO.Directory]::CreateDirectory($args[1]) | Out-Null
    $global:LASTEXITCODE = 1
}
"""
    result = run_update(project, make_archive(case, payload), wrapper)
    assert result.returncode == 1
    assert "Backup file/directory count changed" in result.stdout
    assert files_under(project) == original


def test_concurrent_updater_is_rejected_without_modifying_project(transfer_case):
    case, project, payload, original = transfer_case
    lock = str(case / ".Original Project.update.lock").replace("'", "''")
    wrapper = (
        "$HeldLock = [System.IO.File]::Open('" + lock
        + "', 'OpenOrCreate', 'ReadWrite', 'None')"
    )
    result = run_update(project, make_archive(case, payload), wrapper)
    assert result.returncode == 1
    assert files_under(project) == original
    assert not list(case.glob("Original Project_backup_*"))


def test_long_git_reference_paths_are_verified_in_backup(transfer_case):
    case, project, payload, original = transfer_case
    relative = ".git/refs/checkpoints/" + "/".join(["x" * 32] * 4) + "/reference"
    reference = project / relative
    extended = Path("\\\\?\\" + str(reference))
    extended.parent.mkdir(parents=True)
    extended.write_bytes(b"preserved long Git reference\n")
    result = run_update(project, make_archive(case, payload))
    assert result.returncode == 0, result.stdout + result.stderr
    backups = [path for path in case.glob("Original Project_backup_*") if path.is_dir()]
    backed_up = Path("\\\\?\\" + str(backups[0] / relative))
    assert backed_up.read_bytes() == extended.read_bytes()
