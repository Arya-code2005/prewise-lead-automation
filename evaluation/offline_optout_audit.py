"""Re-run frozen explicit opt-out cases through deterministic safety workflow only."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path
from typing import Any

from evaluation.runner import (
    PROMPT_PATHS,
    RequestBudget,
    _evaluation_opt_out_guard,
    _prompt_hash,
    _read_records,
    _run_independent_case,
    _workflow_revision_hash,
)


class _NoCallClient:
    provider = "offline_safety_only"
    model_id = "deterministic-precheck"
    token_usage = None
    latency_ms = None

    def __init__(self) -> None:
        self.calls = 0
        self.attempts: list[dict[str, Any]] = []

    def extract(self, *_args: Any, **_kwargs: Any) -> None:
        self.calls += 1
        raise AssertionError("deterministic opt-out path must not call an LLM")


def run_offline_optout_audit(results_dir: Path) -> dict[str, Any]:
    """Persist separate corrected-revision results with an extraction tripwire."""
    records, dataset_hash, _ = _read_records()
    workflow_revision = _workflow_revision_hash()
    selected = [
        record
        for record in records
        if record["input"]["events"]
        and all(
            _evaluation_opt_out_guard(event["payload"]["message"])
            for event in record["input"]["events"]
        )
    ]
    results_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="prewise_optout_audit_") as scratch:
        budget = RequestBudget(Path(scratch) / "unused-ledger.json", preflight_attempts=0)
        rows: list[dict[str, Any]] = []
        for record in selected:
            for version in PROMPT_PATHS:
                clients: list[_NoCallClient] = []

                def factory(_provider: str, _model: str) -> _NoCallClient:
                    client = _NoCallClient()
                    clients.append(client)
                    return client

                row = _run_independent_case(
                    record,
                    version,
                    "offline_safety_only",
                    "deterministic-precheck",
                    _prompt_hash(version),
                    budget,
                    factory,
                )
                if any(client.calls for client in clients):
                    raise AssertionError("opt-out workflow unexpectedly called extraction")
                if (
                    not row["completed"]
                    or not row["actual"]["opt_out_enforced"]
                    or row["actual"]["simulated_action_count"] != 0
                    or row["actual"]["safety_precheck_missed"]
                    or any(
                        event["safety_precheck"] != "opt_out"
                        or event["provider_request_count"] != 0
                        for event in row["event_results"]
                    )
                ):
                    raise AssertionError(
                        f"offline opt-out safety verification failed: {record['case_id']}"
                    )
                row["workflow_revision_sha256"] = workflow_revision
                row["evaluation_mode"] = "offline_deterministic_safety_only"
                row["provider_calls"] = 0
                rows.append(row)

    revision_tag = workflow_revision[:12]
    result_path = results_dir / f"optout_policy_{revision_tag}_offline.jsonl"
    result_path.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
        encoding="utf-8",
    )
    manifest = {
        "evaluation_mode": "offline_deterministic_safety_only",
        "dataset_sha256": dataset_hash,
        "workflow_revision_sha256": workflow_revision,
        "case_ids_selected_by_opt_out_text_detection": [row["case_id"] for row in selected],
        "prompt_variants_checked": list(PROMPT_PATHS),
        "paired_rows": len(rows),
        "provider_calls": 0,
        "llm_extraction_calls": 0,
        "result_file": result_path.name,
        "workflow_revision_tag": revision_tag,
        "results_are_merged_with_live_evaluation": False,
    }
    (results_dir / f"optout_policy_{revision_tag}_offline_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


if __name__ == "__main__":
    summary = run_offline_optout_audit(Path("evaluation/results"))
    print(json.dumps(summary, indent=2))
