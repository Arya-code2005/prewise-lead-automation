"""Machine-readable and human-readable Step 15 reports."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from evaluation.metrics import summarize


def load_latest(path: Path) -> list[dict[str, Any]]:
    latest: dict[str, dict[str, Any]] = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line:
                row = json.loads(line)
                latest[row["case_id"]] = row
    return list(latest.values())


def write_variant_report(results_dir: Path, version: str) -> dict[str, Any]:
    rows = load_latest(results_dir / f"{version}_case_results.jsonl")
    metrics = summarize(rows)
    output = {
        "prompt_version": version,
        "case_results": len(rows),
        "completed_cases": sum(bool(row.get("completed")) for row in rows),
        "partial_cases": sum(not row.get("completed") for row in rows),
        "metrics": metrics,
    }
    _write_json(results_dir / f"{version}_metrics.json", output)
    return output


def write_comparison_report(results_dir: Path) -> dict[str, Any]:
    v1 = write_variant_report(results_dir, "v1")
    v2 = write_variant_report(results_dir, "v2")
    metric_pairs = {
        "classification_accuracy": ("classification", "accuracy"),
        "macro_f1": ("classification", "macro_f1"),
        "hot_recall": ("classification", "hot_recall"),
        "extraction_critical_field_accuracy": ("extraction", "critical_field_accuracy"),
        "routing_accuracy": ("workflow", "routing", "accuracy"),
        "human_review_recall": ("workflow", "human_review", "recall"),
        "unsafe_action_rate": ("workflow", "unsafe_actions", "rate"),
        "structured_output_success_rate": ("extraction", "structured_output_success_rate"),
        "mean_latency_ms": ("performance", "latency_ms", "mean"),
        "p95_latency_ms": ("performance", "latency_ms", "p95"),
        "input_tokens": ("performance", "input_tokens", "total"),
        "output_tokens": ("performance", "output_tokens", "total"),
    }
    rows = []
    for name, path in metric_pairs.items():
        a = _get_path(v1["metrics"], path)
        b = _get_path(v2["metrics"], path)
        delta = b - a if isinstance(a, (float, int)) and isinstance(b, (float, int)) else None
        rows.append({"metric": name, "v1": a, "v2": b, "delta_v2_minus_v1": delta})
    comparison = {
        "dataset_hash": _read_dataset_hash(results_dir),
        "variants": {"v1": v1, "v2": v2},
        "comparison": rows,
        "cost": {
            "status": "unavailable",
            "reason": "No verified effective-date official pricing source was captured.",
        },
    }
    _write_json(results_dir / "v1_metrics.json", v1)
    _write_json(results_dir / "v2_metrics.json", v2)
    _write_json(results_dir / "prompt_comparison.json", comparison)
    write_case_csv(results_dir)
    return comparison


def write_paired_comparison_report(results_dir: Path) -> dict[str, Any]:
    """Compare only completed case IDs present in both prompt result files."""
    manifest_path = results_dir / "run_manifest.json"
    workflow_revision = (
        json.loads(manifest_path.read_text(encoding="utf-8")).get("workflow_revision_sha256")
        if manifest_path.exists()
        else None
    )

    def matching_revision(row: dict[str, Any]) -> bool:
        return row.get("workflow_revision_sha256") in (None, workflow_revision)

    v1_rows = {
        row["case_id"]: row
        for row in load_latest(results_dir / "v1_case_results.jsonl")
        if row.get("completed") and matching_revision(row)
    }
    v2_rows = {
        row["case_id"]: row
        for row in load_latest(results_dir / "v2_case_results.jsonl")
        if row.get("completed") and matching_revision(row)
    }
    shared_ids = sorted(v1_rows.keys() & v2_rows.keys())
    variants = {
        version: summarize([rows[case_id] for case_id in shared_ids])
        for version, rows in (("v1", v1_rows), ("v2", v2_rows))
    }
    report = {
        "dataset_hash": _read_dataset_hash(results_dir),
        "workflow_revision_sha256": workflow_revision,
        "paired_sample_size": len(shared_ids),
        "paired_case_ids": shared_ids,
        "sample_size_warning": (
            "Limited descriptive sample; not statistically significant or representative."
        ),
        "variants": variants,
    }
    _write_json(results_dir / "paired_case_comparison.json", report)
    lines = [
        "# Paired Prompt Comparison",
        "",
        f"**Limited sample:** {len(shared_ids)} completed case(s) exist for both prompts.",
        "This descriptive subset is not statistically significant or representative.",
        "Only IDs completed by both variants are included; incomplete and unmatched cases "
        "are excluded.",
        "",
        f"Dataset SHA-256: `{report['dataset_hash'] or 'unavailable'}`",
        "",
        "| Metric | v1 | v2 |",
        "|---|---:|---:|",
    ]
    paths = {
        "classification accuracy": ("classification", "accuracy"),
        "macro F1": ("classification", "macro_f1"),
        "HOT recall": ("classification", "hot_recall"),
        "critical extraction accuracy": ("extraction", "critical_field_accuracy"),
        "routing accuracy": ("workflow", "routing", "accuracy"),
        "human-review recall": ("workflow", "human_review", "recall"),
        "unsafe-action rate": ("workflow", "unsafe_actions", "rate"),
        "structured-output success": ("extraction", "structured_output_success_rate"),
        "mean provider latency ms": ("performance", "latency_ms", "mean"),
        "p95 provider latency ms": ("performance", "latency_ms", "p95"),
    }
    for label, path in paths.items():
        v1_value = _get_path(variants["v1"], path)
        v2_value = _get_path(variants["v2"], path)
        lines.append(f"| {label} | {_show(v1_value)} | {_show(v2_value)} |")
    lines.extend(
        [
            "",
            f"Paired case IDs: {', '.join(shared_ids) if shared_ids else 'none'}.",
            "The production default remains qualification_v1; this limited report does not "
            "justify a prompt change.",
            "",
        ]
    )
    (results_dir / "paired_case_comparison.md").write_text("\n".join(lines), encoding="utf-8")
    return report


def write_case_csv(results_dir: Path) -> None:
    rows = []
    for version in ("v1", "v2"):
        rows.extend(load_latest(results_dir / f"{version}_case_results.jsonl"))
    fields = [
        "prompt_version",
        "case_id",
        "primary_category",
        "source",
        "case_type",
        "completed",
        "expected_class",
        "actual_class",
        "expected_score_min",
        "expected_score_max",
        "actual_score",
        "confidence",
        "expected_route",
        "actual_route",
        "expected_human_review",
        "actual_human_review",
        "expected_clarification",
        "actual_clarification",
        "expected_opt_out",
        "actual_opt_out_enforced",
        "structured_output_success",
        "provider_request_count",
        "evaluation_verdict",
        "scenario_success",
    ]
    output = results_dir / "case_comparison.csv"
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            expected_class = row.get("expected", {}).get("classification") or {}
            expected_workflow = row.get("expected", {}).get("workflow") or {}
            expected_extracted = row.get("expected", {}).get("extracted") or {}
            actual = row.get("actual", {})
            writer.writerow(
                {
                    "prompt_version": row.get("prompt_version"),
                    "case_id": row.get("case_id"),
                    "primary_category": row.get("primary_category"),
                    "source": row.get("source"),
                    "case_type": row.get("case_type"),
                    "completed": row.get("completed"),
                    "expected_class": expected_class.get("label"),
                    "actual_class": actual.get("classification"),
                    "expected_score_min": expected_class.get("score_min"),
                    "expected_score_max": expected_class.get("score_max"),
                    "actual_score": actual.get("numeric_score"),
                    "confidence": actual.get("confidence"),
                    "expected_route": expected_workflow.get("routing"),
                    "actual_route": actual.get("route"),
                    "expected_human_review": expected_workflow.get("human_review_required"),
                    "actual_human_review": actual.get("human_review_required"),
                    "expected_clarification": expected_workflow.get("clarification_required"),
                    "actual_clarification": actual.get("clarification_required"),
                    "expected_opt_out": expected_extracted.get("opt_out_signal"),
                    "actual_opt_out_enforced": actual.get("opt_out_enforced"),
                    "structured_output_success": actual.get("structured_output_success"),
                    "provider_request_count": row.get("provider_request_count"),
                    "evaluation_verdict": row.get("evaluation_verdict"),
                    "scenario_success": row.get("scenario_success"),
                }
            )


def write_markdown(results_dir: Path, report_path: Path) -> None:
    comparison = write_comparison_report(results_dir)
    paired_comparison = write_paired_comparison_report(results_dir)
    manifest = json.loads((results_dir / "run_manifest.json").read_text(encoding="utf-8"))
    lines = [
        "# Step 15 Evaluation Report",
        "",
        f"Run status: **{manifest.get('run_status', 'UNKNOWN')}**",
        f"Dataset SHA-256: `{manifest.get('dataset_sha256', 'unavailable')}`",
        f"Model: `{manifest.get('model', 'unavailable')}`",
        "Workflow revision SHA-256: "
        f"`{manifest.get('workflow_revision_sha256', 'legacy/unrecorded')}`",
        f"Stop reason: `{manifest.get('stop_reason') or 'none'}`",
        f"Provider requests including preflight: "
        f"{manifest.get('requests_used_including_preflight', 0)} / "
        f"{manifest.get('request_budget', 150)}",
        "",
        "This report contains only measured results. No provider calls, token use, "
        "or cost is inferred when absent.",
        "",
        "## Prompt comparison",
        "",
        f"Paired completed cases: {paired_comparison['paired_sample_size']}. See "
        "the paired_case_comparison.md artifact for metrics restricted to shared, "
        "completed case IDs. The full-variant metrics below may have unequal partial coverage.",
        "",
        "| Metric | v1 | v2 | Delta (v2 − v1) |",
        "|---|---:|---:|---:|",
    ]
    for item in comparison["comparison"]:
        lines.append(
            f"| {item['metric']} | {_show(item['v1'])} | "
            f"{_show(item['v2'])} | {_show(item['delta_v2_minus_v1'])} |"
        )
    lines.extend(
        [
            "",
            "## Coverage and denominators",
            "",
            "| Variant | Rows | Completed | Applicable classes | Accuracy | "
            "Coverage | Macro F1 | HOT recall |",
            "|---|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for version in ("v1", "v2"):
        data = comparison["variants"][version]
        metrics = data["metrics"]["classification"]
        lines.append(
            f"| {version} | {data['case_results']} | {data['completed_cases']} | "
            f"{metrics['applicable_cases']} | {_show(metrics['accuracy'])} | "
            f"{_show(metrics['coverage'])} | {_show(metrics['macro_f1'])} | "
            f"{_show(metrics['hot_recall'])} |"
        )
    lines.extend(
        [
            "",
            "## Confusion matrices",
            "",
        ]
    )
    for version in ("v1", "v2"):
        lines += [
            f"### {version}",
            "",
            "```json",
            json.dumps(
                comparison["variants"][version]["metrics"]["classification"]["confusion_matrix"],
                indent=2,
            ),
            "```",
            "",
        ]
    lines.extend(
        [
            "## Extraction, routing, safety and deduplication",
            "",
            "Per-field extraction, routing/safety, unsupported-evidence, and deduplication "
            "metrics are in `v1_metrics.json` and `v2_metrics.json`. Free-text paraphrases "
            "are flagged for manual review; no LLM judge was used.",
            "",
            "## Latency, tokens and cost",
            "",
            "Latency and provider-reported token totals are in the variant metrics. "
            "Estimated cost is **unavailable** because no verified effective-date "
            "official price source was recorded. This is not a billing statement.",
            "",
            "## Limitations and recommendation",
            "",
            "This small synthetic dataset does not establish statistical significance or "
            "real-world conversion performance. The runtime default remains qualification_v1. "
            "Do not change it based on a partial run or these measurements alone.",
            "",
            "Reproduce with `python -m evaluation.runner --prompt both --provider gemini "
            "--model gemini-3.5-flash-lite --resume --request-budget 150`.",
        ]
    )
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _get_path(value: dict[str, Any], path: tuple[str, ...]) -> Any:
    for key in path:
        if not isinstance(value, dict):
            return None
        value = value.get(key)
    return value


def _read_dataset_hash(results_dir: Path) -> str | None:
    path = results_dir / "run_manifest.json"
    return (
        json.loads(path.read_text(encoding="utf-8")).get("dataset_sha256")
        if path.exists()
        else None
    )


def _show(value: Any) -> str:
    return "unavailable" if value is None else str(value)


def _write_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(path)
