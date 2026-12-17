import json
import subprocess
import sys


def test_recovery_cli_demo_creates_failure_and_bounded_exhaustion(tmp_path):
    database = tmp_path / "recovery-cli.sqlite"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/recover.py",
            "--database-url",
            f"sqlite:///{database}",
            "demo-failure",
            "--retry-exhaustion",
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    outputs = [json.loads(line) for line in result.stdout.splitlines()]
    assert outputs[0]["status"] == "FAILED"
    assert [item["recovery"] for item in outputs[1:]] == [
        "RETRY_FAILED",
        "RETRY_FAILED",
        "RETRY_EXHAUSTED",
    ]
