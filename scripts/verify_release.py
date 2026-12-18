"""Check publication candidates, links and preserved evidence without exposing secrets."""

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path
from urllib.parse import unquote

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
TEXT_SUFFIXES = {".py", ".md", ".toml", ".json", ".jsonl", ".txt", ".yaml", ".yml", ".example"}
KEY_PATTERN = re.compile(r"AIza[0-9A-Za-z_-]{35}|sk-[0-9A-Za-z_-]{24,}")


def git(*args):
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True
    ).stdout


def scan_credentials(content, configured_key):
    # Return categories only. Credential values stay in process memory.
    categories = []
    if configured_key and configured_key in content:
        categories.append("configured_provider_key")
    for match in KEY_PATTERN.finditer(content):
        candidate = match.group()
        placeholders = ("synthetic", "example", "placeholder")
        if not any(word in candidate.casefold() for word in placeholders):
            categories.append("provider_key_pattern")
    return sorted(set(categories))


def verify():
    names = git("ls-files", "--cached", "--others", "--exclude-standard", "-z")
    candidates = sorted(set(names.decode("utf-8").split("\0")) - {""})
    configuration = dotenv_values(ROOT / ".env")
    configured_key = configuration.get("LLM_API_KEY") or ""
    if len(configured_key) < 12:
        configured_key = ""
    findings = []
    broken_links = []
    reviewed_text_files = 0
    email_domains = set()
    for name in candidates:
        path = ROOT / name
        if path.suffix not in TEXT_SUFFIXES:
            continue
        content = path.read_text(encoding="utf-8-sig", errors="replace")
        reviewed_text_files += 1
        categories = scan_credentials(content, configured_key)
        if categories:
            findings.append({"file": name, "categories": categories})
        email_domains.update(re.findall(r"[\w.+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})", content))
        if path.suffix != ".md":
            continue
        prose = re.sub(r"```.*?```", "", content, flags=re.DOTALL)
        for destination in re.findall(r"!?\[[^\]]*\]\(([^)]+)\)", prose):
            destination = unquote(destination.strip().strip("<>"))
            if not destination or re.match(r"(?:[a-zA-Z][\w+.-]*:|#|/)", destination):
                continue
            local_path = destination.split("#", 1)[0]
            if not (path.parent / local_path).exists():
                broken_links.append({"file": name, "target": destination})
    history = git("log", "--all", "--format=", "--patch", "--no-ext-diff", "--no-textconv")
    history_categories = scan_credentials(history.decode("utf-8", errors="replace"), configured_key)
    tracked_private = git(
        "ls-files", "--", ".env", ".venv", ".venv-local", "*.db", "*.sqlite*"
    ).decode().splitlines()
    ignored = subprocess.run(
        ["git", "check-ignore", ".env", ".venv/pyvenv.cfg", ".venv-local/pyvenv.cfg",
         "data/demo/check.sqlite3", "check.tmp"],
        cwd=ROOT, capture_output=True, text=True, check=False,
    ).stdout.splitlines()
    baseline = json.loads((ROOT / "reports/continuation_baseline_hashes.json").read_text())
    changed_evidence = []
    for name, digest in baseline.items():
        if name == "evaluation/results/request_ledger.json":
            continue
        path = ROOT / name
        if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            changed_evidence.append(name)
    ledger = json.loads((ROOT / "evaluation/results/request_ledger.json").read_text())
    return {
        "credential_scan": {
            "candidate_text_files": reviewed_text_files,
            "findings": findings,
            "history_findings": history_categories,
            "configured_key_value_emitted": False,
            "limits": "Exact configured key and provider patterns. No exhaustive secret proof.",
        },
        "privacy_review": {
            "email_domains_for_review": sorted(email_domains),
            "limits": (
                "Fixture provenance also requires review. Patterns cannot prove anonymization."
            ),
        },
        "ignored_paths": ignored,
        "tracked_private_paths": tracked_private,
        "broken_markdown_links": broken_links,
        "preservation": {
            "checked_files": len(baseline) - 1,
            "changed_original_artifacts": changed_evidence,
            "ledger_change_expected": True,
            "requests_used": ledger["requests_used"],
            "remaining_requests": ledger["maximum"] - ledger["requests_used"],
        },
        "publication_blocking_findings": bool(findings or history_categories or tracked_private),
        "checks_passed": not (
            findings or history_categories or tracked_private or changed_evidence or broken_links
        ) and len(ignored) == 5,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = verify()
    content = json.dumps(result, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(content, encoding="utf-8")
    print(content)
    return 0 if result["checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
