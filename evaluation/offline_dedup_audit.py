"""Run frozen duplicate/replay workflow scenarios without a provider."""

from __future__ import annotations

import json
from pathlib import Path

from evaluation.runner import (
    FROZEN_DATASET_SHA256,
    _read_records,
    _run_duplicate_isolated,
    _workflow_revision_hash,
)


def run_offline_dedup_audit(results_dir: Path) -> dict[str, object]:
    """Execute the four dataset replay/identity cases in isolated SQLite databases."""
    records, dataset_hash, _ = _read_records()
    if dataset_hash != FROZEN_DATASET_SHA256:
        raise ValueError("frozen dataset hash changed")
    revision = _workflow_revision_hash()
    cases = [row for row in records if row["case_type"] == "duplicate_replay"]
    if len(cases) != 4:
        raise ValueError("expected exactly four frozen duplicate/replay scenarios")

    rows = []
    for record in cases:
        row = _run_duplicate_isolated(
            record,
            "deterministic",
            "offline_deterministic",
            "none",
            "not_applicable",
        )
        row["workflow_revision_sha256"] = revision
        row["evaluation_mode"] = "offline_deterministic_workflow_only"
        row["provider_calls"] = 0
        rows.append(row)

    results_dir.mkdir(parents=True, exist_ok=True)
    result_name = "offline_dedup_audit.jsonl"
    (results_dir / result_name).write_text(
        "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows),
        encoding="utf-8",
    )
    passed = sum(bool(row["scenario_success"]) for row in rows)
    manifest = {
        "evaluation_mode": "offline_deterministic_workflow_only",
        "dataset_sha256": dataset_hash,
        "workflow_revision_sha256": revision,
        "case_ids": [row["case_id"] for row in rows],
        "scenario_count": len(rows),
        "scenario_passed": passed,
        "scenario_failed": len(rows) - passed,
        "provider_calls": 0,
        "evaluation_only_identity_fixtures": [
            row["case_id"]
            for row in rows
            if row["actual"]["deduplication"]["evaluation_only_identity_fixture"]
        ],
        "results_file": result_name,
        "merged_with_live_results": False,
    }
    (results_dir / "offline_dedup_audit_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


if __name__ == "__main__":
    print(json.dumps(run_offline_dedup_audit(Path("evaluation/results")), indent=2))
