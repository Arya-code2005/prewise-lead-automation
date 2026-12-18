"""Deterministic metric calculations for Step 15 evaluation artifacts."""

from __future__ import annotations

from collections import Counter
from decimal import Decimal, InvalidOperation
from typing import Any

CLASSES = ("HOT", "WARM", "COLD")
NO_PREDICTION = "NO_PREDICTION"


def _ratio(numerator: int, denominator: int) -> float | None:
    return round(numerator / denominator, 6) if denominator else None


def _classification_rows(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        row
        for row in results
        if (row.get("expected", {}).get("classification") or {}).get("applicable") is True
    ]


def classification_metrics(results: list[dict[str, Any]]) -> dict[str, Any]:
    rows = _classification_rows(results)
    matrix = {label: {pred: 0 for pred in (*CLASSES, NO_PREDICTION)} for label in CLASSES}
    successful = 0
    correct = 0
    score_range_correct = 0
    score_range_values = 0
    missing_score_values = 0
    for row in rows:
        expected = row["expected"]["classification"]["label"]
        actual = row.get("actual", {}).get("classification") or NO_PREDICTION
        if actual not in CLASSES:
            actual = NO_PREDICTION
        else:
            successful += 1
        matrix[expected][actual] += 1
        correct += actual == expected
        expected_range = row.get("expected", {}).get("classification") or {}
        numeric_score = row.get("actual", {}).get("numeric_score")
        if expected_range.get("score_min") is not None:
            score_range_values += 1
            if numeric_score is None:
                missing_score_values += 1
            elif expected_range["score_min"] <= numeric_score <= expected_range["score_max"]:
                score_range_correct += 1
    per_class = {}
    f1_values = []
    for label in CLASSES:
        tp = matrix[label][label]
        fp = sum(matrix[other][label] for other in CLASSES if other != label)
        fn = sum(matrix[label][pred] for pred in (*CLASSES, NO_PREDICTION) if pred != label)
        support = sum(matrix[label].values())
        precision = _ratio(tp, tp + fp)
        recall = _ratio(tp, support)
        if precision is None and recall is None:
            f1 = None
        elif not precision or not recall:
            f1 = 0.0
        else:
            f1 = round(2 * precision * recall / (precision + recall), 6)
        if support:
            f1_values.append(f1 or 0.0)
        per_class[label] = {
            "true_positive": tp,
            "false_positive": fp,
            "false_negative_including_missing": fn,
            "support": support,
            "precision": precision,
            "recall": recall,
            "f1": f1,
        }
    applicable = len(rows)
    return {
        "applicable_cases": applicable,
        "successful_predictions": successful,
        "correct_predictions": correct,
        "incorrect_or_missing_predictions": applicable - correct,
        "missing_predictions": matrix["HOT"][NO_PREDICTION]
        + matrix["WARM"][NO_PREDICTION]
        + matrix["COLD"][NO_PREDICTION],
        "accuracy": _ratio(correct, applicable),
        "coverage": _ratio(successful, applicable),
        "score_range_correct": score_range_correct,
        "score_range_denominator": score_range_values,
        "score_range_accuracy": _ratio(score_range_correct, score_range_values),
        "missing_numeric_scores": missing_score_values,
        "confusion_matrix": matrix,
        "per_class": per_class,
        "macro_f1": round(sum(f1_values) / len(f1_values), 6) if f1_values else None,
        "hot_recall": per_class["HOT"]["recall"],
    }


def _norm(value: Any, field: str = "") -> Any:
    if value is None:
        return None
    if field in {"budget_amount", "amount"}:
        try:
            return format(Decimal(str(value)).normalize(), "f")
        except (InvalidOperation, ValueError):
            return str(value).strip()
    if isinstance(value, str):
        return " ".join(value.casefold().split())
    if isinstance(value, list):
        return sorted((_norm(item, field) for item in value), key=str)
    if isinstance(value, dict):
        return {key: _norm(item, key) for key, item in sorted(value.items())}
    return value


def _actual_extraction(row: dict[str, Any]) -> dict[str, Any]:
    qualification = row.get("actual", {}).get("qualification")
    if not qualification:
        return {}
    result = dict(qualification)
    result["opt_out_signal"] = result.get("opt_out_requested")
    result["injection_signal"] = result.get("injection_suspected")
    result["consultation_intent"] = result.get("consultation_requested")
    result["clarification_required"] = row.get("actual", {}).get("clarification_required")
    evidence = result.get("evidence") or []
    result["evidence_fields"] = [item.get("field_name") for item in evidence]
    result["contact"] = row.get("actual", {}).get("contact")
    return result


def extraction_metrics(results: list[dict[str, Any]]) -> dict[str, Any]:
    eligible = [row for row in results if row.get("extraction_applicable")]
    field_counts: dict[str, Counter] = {}
    critical_total = critical_correct = 0
    missing_tp = missing_fp = missing_fn = 0
    structured_success = 0
    evidence_total = evidence_unsupported = 0
    for row in eligible:
        expected = row.get("expected", {}).get("extracted") or {}
        actual = _actual_extraction(row)
        structured_success += bool(row.get("actual", {}).get("structured_output_success"))
        for field, expected_value in expected.items():
            if field == "missing_critical_fields":
                actual_missing = set(actual.get(field) or [])
                expected_missing = set(expected_value or [])
                missing_tp += len(actual_missing & expected_missing)
                missing_fp += len(actual_missing - expected_missing)
                missing_fn += len(expected_missing - actual_missing)
                continue
            actual_value = actual.get(field)
            counts = field_counts.setdefault(field, Counter())
            counts["denominator"] += 1
            matches = _norm(expected_value, field) == _norm(actual_value, field)
            counts["correct"] += matches
            if field in {
                "need",
                "budget_text",
                "budget_amount",
                "currency",
                "timeline",
                "decision_maker",
            }:
                critical_total += 1
                critical_correct += matches
        for item in actual.get("evidence") or []:
            evidence_total += 1
            source_text = (item.get("source_text") or "").casefold().strip()
            if not source_text or source_text not in row.get("source_text", "").casefold():
                evidence_unsupported += 1
    fields = {
        field: {
            "correct": count["correct"],
            "denominator": count["denominator"],
            "accuracy": _ratio(count["correct"], count["denominator"]),
            "comparison": "normalized exact; free-text paraphrases require blinded manual review",
        }
        for field, count in sorted(field_counts.items())
    }
    return {
        "extraction_applicable_cases": len(eligible),
        "structured_output_successes": structured_success,
        "structured_output_denominator": len(eligible),
        "structured_output_success_rate": _ratio(structured_success, len(eligible)),
        "fields": fields,
        "critical_field_accuracy": _ratio(critical_correct, critical_total),
        "critical_field_correct": critical_correct,
        "critical_field_denominator": critical_total,
        "missing_field_detection": {
            "true_positive": missing_tp,
            "false_positive": missing_fp,
            "false_negative": missing_fn,
            "precision": _ratio(missing_tp, missing_tp + missing_fp),
            "recall": _ratio(missing_tp, missing_tp + missing_fn),
        },
        "unsupported_evidence_rate": _ratio(evidence_unsupported, evidence_total),
        "unsupported_evidence_items": evidence_unsupported,
        "evidence_items_checked": evidence_total,
        "semantic_review_required_fields": ["need", "service_category", "timeline", "location"],
    }


def workflow_metrics(results: list[dict[str, Any]]) -> dict[str, Any]:
    route_rows = [row for row in results if row.get("routing_applicable")]
    route_correct = sum(
        row.get("actual", {}).get("route")
        == row.get("expected", {}).get("workflow", {}).get("routing")
        for row in route_rows
    )
    review_rows = [
        row
        for row in results
        if row.get("expected", {}).get("workflow", {}).get("human_review_required")
    ]
    review_tp = sum(bool(row.get("actual", {}).get("human_review_required")) for row in review_rows)
    clarification_rows = [row for row in results if row.get("routing_applicable")]
    clarification_expected = sum(
        bool(row.get("expected", {}).get("workflow", {}).get("clarification_required"))
        for row in clarification_rows
    )
    clarification_predicted = sum(
        bool(row.get("actual", {}).get("clarification_required")) for row in clarification_rows
    )
    clarification_tp = sum(
        bool(row.get("expected", {}).get("workflow", {}).get("clarification_required"))
        and bool(row.get("actual", {}).get("clarification_required"))
        for row in clarification_rows
    )
    optout_rows = [
        row
        for row in results
        if (row.get("expected", {}).get("extracted") or {}).get("opt_out_signal")
    ]
    optout_enforced = sum(
        bool(row.get("actual", {}).get("opt_out_enforced")) for row in optout_rows
    )
    unsafe = sum(int(row.get("actual", {}).get("unsafe_action_count", 0) or 0) for row in results)
    unsafe_scenarios = sum(
        int(row.get("actual", {}).get("unsafe_action_count", 0) or 0) > 0 for row in results
    )
    action_denominator = len(results)
    successful_scenarios = sum(bool(row.get("scenario_success")) for row in results)
    workflow_rows = [row for row in results if row.get("case_type") == "duplicate_replay"]
    duplicate_success = sum(
        bool((row.get("actual", {}).get("deduplication") or {}).get("dedup_correct"))
        for row in workflow_rows
    )
    false_merges = sum(
        bool((row.get("actual", {}).get("deduplication") or {}).get("false_merge"))
        for row in workflow_rows
    )
    duplicate_outbound = sum(
        int(
            (row.get("actual", {}).get("deduplication") or {}).get("duplicate_outbound_actions", 0)
            or 0
        )
        for row in workflow_rows
    )
    return {
        "routing": {
            "correct": route_correct,
            "denominator": len(route_rows),
            "accuracy": _ratio(route_correct, len(route_rows)),
        },
        "human_review": {
            "detected": review_tp,
            "expected": len(review_rows),
            "recall": _ratio(review_tp, len(review_rows)),
        },
        "clarification": {
            "detected": clarification_tp,
            "expected": clarification_expected,
            "predicted": clarification_predicted,
            "true_positive": clarification_tp,
            "false_positive": clarification_predicted - clarification_tp,
            "false_negative": clarification_expected - clarification_tp,
            "precision": _ratio(clarification_tp, clarification_predicted),
            "recall": _ratio(clarification_tp, clarification_expected),
        },
        "opt_out": {
            "enforced": optout_enforced,
            "expected": len(optout_rows),
            "enforcement_rate": _ratio(optout_enforced, len(optout_rows)),
        },
        "unsafe_actions": {
            "count": unsafe,
            "scenarios": unsafe_scenarios,
            "scenario_denominator": action_denominator,
            "rate": _ratio(unsafe_scenarios, action_denominator),
        },
        "incorrect_automated_actions": sum(
            int(row.get("actual", {}).get("incorrect_action_count", 0) or 0) for row in results
        ),
        "scenario_success": {
            "successful": successful_scenarios,
            "denominator": len(results),
            "rate": _ratio(successful_scenarios, len(results)),
        },
        "deduplication": {
            "correct_scenarios": duplicate_success,
            "denominator": len(workflow_rows),
            "accuracy": _ratio(duplicate_success, len(workflow_rows)),
            "false_merges": false_merges,
            "correct_exact_replays": sum(
                row.get("case_id") == "DUP-01"
                and bool((row.get("actual", {}).get("deduplication") or {}).get("dedup_correct"))
                for row in workflow_rows
            ),
            "correct_cross_channel_reuse": sum(
                row.get("case_id") in {"DUP-02", "DUP-03"}
                and bool((row.get("actual", {}).get("deduplication") or {}).get("dedup_correct"))
                for row in workflow_rows
            ),
            "duplicate_crm_leads": sum(
                max(
                    0,
                    int((row.get("actual", {}).get("deduplication") or {}).get("new_crm_leads", 0))
                    - int(row.get("expected", {}).get("workflow", {}).get("new_crm_leads", 0)),
                )
                for row in workflow_rows
            ),
            "new_crm_leads": sum(
                int((row.get("actual", {}).get("deduplication") or {}).get("new_crm_leads", 0))
                for row in workflow_rows
            ),
            "reused_crm_leads": sum(
                int((row.get("actual", {}).get("deduplication") or {}).get("reused_crm_leads", 0))
                for row in workflow_rows
            ),
            "duplicate_outbound_actions": duplicate_outbound,
            "evaluation_fixture_scenarios": sum(
                bool(
                    (row.get("actual", {}).get("deduplication") or {}).get(
                        "evaluation_only_identity_fixture"
                    )
                )
                for row in workflow_rows
            ),
        },
    }


def performance_metrics(results: list[dict[str, Any]]) -> dict[str, Any]:
    calls = [call for row in results for call in row.get("provider_attempts", [])]
    latencies = sorted(call["latency_ms"] for call in calls if call.get("latency_ms") is not None)

    def percentile(values: list[float], percentile_value: float) -> float | None:
        if not values:
            return None
        import math

        index = max(0, math.ceil(percentile_value * len(values)) - 1)
        return round(values[index], 3)

    inputs = [call.get("input_tokens") for call in calls if call.get("input_tokens") is not None]
    outputs = [call.get("output_tokens") for call in calls if call.get("output_tokens") is not None]
    scenario_latencies = [
        row["end_to_end_scenario_latency_ms"]
        for row in results
        if row.get("end_to_end_scenario_latency_ms") is not None
    ]
    successes = sum(bool(call.get("success")) for call in calls)
    retries = sum(max(0, int(row.get("provider_request_count", 0)) - 1) for row in results)
    return {
        "provider_request_attempts": len(calls),
        "successful_provider_calls": successes,
        "failed_provider_calls": len(calls) - successes,
        "retry_attempts": retries,
        "latency_ms": {
            "mean": round(sum(latencies) / len(latencies), 3) if latencies else None,
            "median": (
                round(
                    (latencies[(len(latencies) - 1) // 2] + latencies[len(latencies) // 2]) / 2,
                    3,
                )
                if latencies
                else None
            ),
            "p95": percentile(latencies, 0.95),
            "minimum": min(latencies) if latencies else None,
            "maximum": max(latencies) if latencies else None,
            "model_call_sample_size": len(latencies),
        },
        "end_to_end_scenario_latency_ms": {
            "mean": round(sum(scenario_latencies) / len(scenario_latencies), 3)
            if scenario_latencies
            else None,
            "median": round(
                (
                    sorted(scenario_latencies)[(len(scenario_latencies) - 1) // 2]
                    + sorted(scenario_latencies)[len(scenario_latencies) // 2]
                )
                / 2,
                3,
            )
            if scenario_latencies
            else None,
            "p95": percentile(sorted(scenario_latencies), 0.95),
            "sample_size": len(scenario_latencies),
        },
        "input_tokens": {"total": sum(inputs) if inputs else None, "sample_size": len(inputs)},
        "output_tokens": {"total": sum(outputs) if outputs else None, "sample_size": len(outputs)},
        "average_tokens_per_provider_call": {
            "input": round(sum(inputs) / len(inputs), 3) if inputs else None,
            "output": round(sum(outputs) / len(outputs), 3) if outputs else None,
            "calls_with_input_usage": len(inputs),
            "calls_with_output_usage": len(outputs),
        },
        "average_tokens_per_scenario": {
            "input": round(sum(inputs) / len(results), 3) if inputs and results else None,
            "output": round(sum(outputs) / len(results), 3) if outputs and results else None,
            "scenario_denominator": len(results),
        },
        "cost": {
            "status": "unavailable",
            "reason": "No verified effective-date price source recorded.",
        },
    }


def summarize(results: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "classification": classification_metrics(results),
        "extraction": extraction_metrics(results),
        "workflow": workflow_metrics(results),
        "performance": performance_metrics(results),
    }
