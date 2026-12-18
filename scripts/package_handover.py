"""Create a reviewed local source bundle for transfer to another Windows computer."""

import hashlib
import json
import zipfile
from pathlib import Path

from scripts.verify_release import ROOT, git, verify

SOURCE_FOLDERS = {"app", "scripts", "tests", "prompts", "schemas", "evaluation", "docs", "reports"}
ROOT_FILES = {
    ".gitignore", ".gitattributes", ".env.example", "AGENTS.md", "README.md",
    "pyproject.toml", "Makefile", "Setup.ps1", "Start.ps1", "Update-LeadAutomation.ps1",
}


def main():
    checks = verify()
    if not checks["checks_passed"]:
        print("Handover packaging stopped. Resolve the release verification findings first.")
        return 1
    names = git("ls-files", "--cached", "--others", "--exclude-standard", "-z")
    candidates = sorted(set(names.decode("utf-8").split("\0")) - {""})
    output = ROOT / "handover"
    output.mkdir(exist_ok=True)
    target = output / "PrewiseLeadAutomation.zip"
    included = []
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name in candidates:
            relative = Path(name)
            if name not in ROOT_FILES and relative.parts[0] not in SOURCE_FOLDERS:
                continue
            source = ROOT / relative
            source.resolve().relative_to(ROOT)
            archive.write(source, "PrewiseLeadAutomation/" + relative.as_posix())
            included.append(relative.as_posix())
    manifest = {
        "archive": target.name,
        "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
        "file_count": len(included),
        "private_env_included": False,
        "virtual_environments_included": False,
        "git_metadata_included": False,
        "source_files": included,
    }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"archive": "handover/" + target.name, "file_count": len(included)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
