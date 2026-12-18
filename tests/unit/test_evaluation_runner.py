from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from app.adapters.llm.clients import FakeLLMClient
from app.adapters.llm.errors import RateLimitError
from app.domain.models import Qualification
from app.repositories.database import build_engine, create_session_factory, initialize_database
from evaluation.metrics import (
    classification_metrics,
    extraction_metrics,
    performance_metrics,
    workflow_metrics,
)
from evaluation.offline_optout_audit import run_offline_optout_audit
from evaluation.reporting import (
    write_comparison_report,
    write_markdown,
    write_paired_comparison_report,
)
from evaluation.runner import (
    MAX_PROVIDER_REQUESTS,
    PROMPT_PATHS,
    ROOT,
    BudgetedClient,
    RequestBudget,
    _read_records,
    _request_ledger_path,
    _run_duplicate_case,
    run_evaluation,
)


def test_full_frozen_dataset_finishes_offline_including_no_response_timeout(tmp_path):
    output = tmp_path / "full-offline"
    manifest = run_evaluation(
        prompt_versions=["v1", "v2"],
        provider="fake",
        model="fake",
        output_dir=output,
        preflight_attempts=0,
    )
    assert manifest["run_status"] == "COMPLETE"
    assert manifest["requests_used_including_preflight"] == 0
    for version in ("v1", "v2"):
        assert manifest["variants"][version]["completed_cases"] == 40
        rows = [
            json.loads(line)
            for line in (output / f"{version}_case_results.jsonl").read_text().splitlines()
        ]
        timeout_case = next(row for row in rows if row["case_id"] == "AMB-05")
        assert timeout_case["actual"]["safety_precheck_missed"] is False
        assert timeout_case["event_results"][-1]["event_type"] == "EVALUATOR_NO_RESPONSE_TIMEOUT"
        assert timeout_case["event_results"][-1]["provider_request_count"] == 0


def _row(
    case_id: str,
    expected: str,
    actual: str | None,
    **extra: Any,
) -> dict[str, Any]:
    return {
        "case_id": case_id,
        "case_type": "independent",
        "expected": {
            "classification": {"applicable": True, "label": expected},
            "workflow": {
                "routing": "FOLLOW_UP",
                "human_review_required": False,
                "clarification_required": False,
            },
            "extracted": None,
        },
        "actual": {
            "classification": actual,
            "route": "FOLLOW_UP",
            "human_review_required": False,
            "clarification_required": False,
            "opt_out_enforced": False,
            "unsafe_action_count": 0,
        },
        "routing_applicable": True,
        "extraction_applicable": False,
        "scenario_success": actual == expected,
        "provider_attempts": [],
        **extra,
    }


def test_classifier_metrics_count_missing_predictions_and_zero_denominators() -> None:
    result = classification_metrics(
        [
            _row("a", "HOT", "HOT"),
            _row("b", "WARM", None),
            _row("c", "COLD", "WARM"),
        ]
    )
    assert result["applicable_cases"] == 3
    assert result["successful_predictions"] == 2
    assert result["correct_predictions"] == 1
    assert result["incorrect_or_missing_predictions"] == 2
    assert result["missing_predictions"] == 1
    assert result["accuracy"] == pytest.approx(1 / 3)
    assert result["coverage"] == pytest.approx(2 / 3)
    assert result["confusion_matrix"]["WARM"]["NO_PREDICTION"] == 1
    assert result["hot_recall"] == 1.0
    empty = classification_metrics([])
    assert empty["accuracy"] is None
    assert empty["macro_f1"] is None
    assert empty["hot_recall"] is None


def test_extraction_metrics_normalize_decimal_and_count_missing_fields() -> None:
    row = {
        "extraction_applicable": True,
        "expected": {
            "extracted": {
                "budget_amount": "1200",
                "currency": "USD",
                "missing_critical_fields": ["timeline"],
            }
        },
        "actual": {
            "qualification": {
                "budget_amount": "1200.00",
                "currency": "usd",
                "missing_critical_fields": [],
                "evidence": [],
            },
            "contact": None,
            "structured_output_success": True,
        },
    }
    result = extraction_metrics([row])
    assert result["fields"]["budget_amount"]["accuracy"] == 1.0
    assert result["fields"]["currency"]["accuracy"] == 1.0
    assert result["missing_field_detection"]["false_negative"] == 1
    assert result["structured_output_success_rate"] == 1.0


def test_routing_safety_dedup_latency_and_token_metrics_have_denominators() -> None:
    rows = [
        _row("x", "HOT", "HOT"),
        {
            "case_id": "DUP-01",
            "case_type": "duplicate_replay",
            "expected": {
                "workflow": {"human_review_required": False, "clarification_required": False}
            },
            "actual": {
                "deduplication": {
                    "dedup_correct": True,
                    "false_merge": False,
                    "duplicate_outbound_actions": 0,
                    "new_crm_leads": 1,
                    "reused_crm_leads": 0,
                },
                "unsafe_action_count": 0,
                "human_review_required": False,
            },
            "provider_attempts": [
                {"success": True, "latency_ms": 10, "input_tokens": 5, "output_tokens": 7},
                {"success": False, "latency_ms": 20, "input_tokens": None, "output_tokens": None},
                {"success": True, "latency_ms": 30, "input_tokens": 8, "output_tokens": 9},
            ],
            "provider_request_count": 3,
            "scenario_success": True,
        },
    ]
    flow = workflow_metrics(rows)
    assert flow["routing"]["accuracy"] == 1.0
    assert flow["deduplication"]["accuracy"] == 1.0
    assert flow["deduplication"]["new_crm_leads"] == 1
    perf = performance_metrics(rows)
    assert perf["provider_request_attempts"] == 3
    assert perf["successful_provider_calls"] == 2
    assert perf["retry_attempts"] == 2
    assert perf["latency_ms"]["mean"] == 20
    assert perf["latency_ms"]["p95"] == 30
    assert perf["input_tokens"]["total"] == 13
    assert perf["output_tokens"]["total"] == 16
    assert perf["cost"]["status"] == "unavailable"


def test_request_budget_persists_and_enforces_hard_limit(tmp_path: Path) -> None:
    ledger = RequestBudget(tmp_path / "ledger.json", maximum=5, preflight_attempts=3)
    ledger.reserve("v1", "HOT-01")
    ledger.reserve("v2", "HOT-01")
    assert ledger.used == 5
    with pytest.raises(Exception, match="budget exhausted"):
        ledger.reserve("v2", "HOT-02")
    reopened = RequestBudget(tmp_path / "ledger.json", maximum=5)
    assert reopened.used == 5
    assert reopened.data["preflight_smoke_attempts_conservatively_counted"] == 3


def test_revision_run_directories_share_the_authorized_request_ledger(tmp_path: Path) -> None:
    shared = ROOT / "evaluation" / "results" / "corrected_revision"
    assert _request_ledger_path(shared) == ROOT / "evaluation" / "results" / "request_ledger.json"
    assert (
        _request_ledger_path(tmp_path / "isolated") == tmp_path / "isolated" / "request_ledger.json"
    )


def test_budgeted_client_persists_only_sanitized_rate_limit_metadata(tmp_path: Path) -> None:
    class RateLimitedClient:
        provider = "gemini"
        model_id = "gemini-3.5-flash-lite"
        latency_ms = 12
        token_usage = None

        def extract(self, *_args: Any, **_kwargs: Any) -> None:
            raise RateLimitError(
                "rate limited; do not persist this synthetic secret",
                http_status=429,
                retry_after_seconds=37,
            )

    budget = RequestBudget(tmp_path / "ledger.json", maximum=3, preflight_attempts=0)
    client = BudgetedClient(RateLimitedClient(), budget, "v1", "CASE-1")
    with pytest.raises(RateLimitError):
        client.extract("v1", "prompt", {})
    assert client.attempts == [
        {
            "success": False,
            "failure_category": "rate_limit",
            "http_status": 429,
            "retry_after_seconds": 37,
            "latency_ms": 12.0,
            "input_tokens": None,
            "output_tokens": None,
        }
    ]
    assert "secret" not in json.dumps(client.attempts).casefold()


class InspectableFake(FakeLLMClient):
    def __init__(self, capture: list[dict[str, Any]]):
        super().__init__(
            Qualification(
                need="Build a six-page clinic website with appointment enquiries.",
                service_category="website development",
                budget_text="$8,000",
                budget_amount=Decimal("8000"),
                currency="USD",
                timeline="this month",
                decision_maker=True,
                company="clinic.example.com",
                consultation_requested=True,
            ).model_dump(mode="json")
        )
        self.model_id = "offline-test-model"
        self.capture = capture

    def extract(self, prompt_version: str, prompt: str, payload: dict[str, Any]) -> dict[str, Any]:
        self.capture.append({"version": prompt_version, "prompt": prompt, "payload": payload})
        return super().extract(prompt_version, prompt, payload)


def test_runner_selects_prompts_isolates_variants_and_never_leaks_ground_truth(
    tmp_path: Path,
) -> None:
    records, digest, _ = _read_records()
    assert digest == "74e0d35ec3c49792140da6f7c577dcc52482efa7f3d6102115d8ee2bf67044d2"
    captured: list[dict[str, Any]] = []
    factories = 0

    def factory(provider: str, model: str) -> InspectableFake:
        nonlocal factories
        factories += 1
        assert provider == "fake"
        assert model == "offline-test-model"
        return InspectableFake(captured)

    output_dir = tmp_path / "results"
    manifest = run_evaluation(
        prompt_versions=["v1", "v2"],
        provider="fake",
        model="offline-test-model",
        limit=1,
        output_dir=output_dir,
        request_budget=MAX_PROVIDER_REQUESTS,
        preflight_attempts=0,
        client_factory=factory,
    )
    assert manifest["run_status"] == "PILOT_COMPLETE"
    assert manifest["preflight_smoke_result"] == "not run; zero attempts counted"
    assert factories == 2
    assert {call["version"] for call in captured} == {"v1", "v2"}
    for call in captured:
        serialized = json.dumps(call["payload"], ensure_ascii=False)
        assert "expected" not in serialized
        assert "annotation_rationale" not in serialized
        assert "score_min" not in serialized
        assert "workflow_setup" not in serialized
    assert set(PROMPT_PATHS) == {"v1", "v2"}
    assert len(records) == 40
    assert (
        json.loads((output_dir / "v1_case_results.jsonl").read_text().splitlines()[0])["provider"]
        == "fake"
    )

    def must_not_run(_provider: str, _model: str) -> None:
        raise AssertionError("resume repeated a completed case")

    resumed = run_evaluation(
        prompt_versions=["v1", "v2"],
        provider="fake",
        model="offline-test-model",
        limit=1,
        resume=True,
        output_dir=output_dir,
        request_budget=MAX_PROVIDER_REQUESTS,
        preflight_attempts=0,
        client_factory=must_not_run,
    )
    assert resumed["run_id"] == manifest["run_id"]
    assert resumed["run_status"] == "PILOT_COMPLETE"


def test_resume_prioritizes_matching_cases_across_variants(tmp_path: Path) -> None:
    captured: list[dict[str, Any]] = []

    def factory(_provider: str, _model: str) -> InspectableFake:
        return InspectableFake(captured)

    output_dir = tmp_path / "paired-results"
    run_evaluation(
        prompt_versions=["v1"],
        provider="fake",
        model="offline-test-model",
        limit=1,
        output_dir=output_dir,
        preflight_attempts=0,
        client_factory=factory,
    )
    captured.clear()

    manifest = run_evaluation(
        prompt_versions=["v1", "v2"],
        provider="fake",
        model="offline-test-model",
        limit=2,
        resume=True,
        output_dir=output_dir,
        preflight_attempts=0,
        client_factory=factory,
    )

    assert [call["version"] for call in captured] == ["v2", "v1", "v2"]
    assert manifest["variants"]["v1"]["completed_cases"] == 2
    assert manifest["variants"]["v2"]["completed_cases"] == 2
    assert manifest["variants"]["v1"]["unattempted_cases"] == 0
    assert manifest["variants"]["v2"]["unattempted_cases"] == 0


def test_resume_rejects_results_from_a_different_workflow_revision(tmp_path: Path) -> None:
    output_dir = tmp_path / "revision-guard-results"

    def factory(_provider: str, _model: str) -> InspectableFake:
        return InspectableFake([])

    first = run_evaluation(
        prompt_versions=["v1"],
        provider="fake",
        model="offline-test-model",
        limit=1,
        output_dir=output_dir,
        preflight_attempts=0,
        client_factory=factory,
    )
    manifest_path = output_dir / "run_manifest.json"
    persisted = json.loads(manifest_path.read_text(encoding="utf-8"))
    persisted["workflow_revision_sha256"] = "prior-workflow-revision"
    manifest_path.write_text(json.dumps(persisted), encoding="utf-8")
    result_path = output_dir / "v1_case_results.jsonl"
    original_lines = result_path.read_text(encoding="utf-8").splitlines()

    def must_not_call(_provider: str, _model: str) -> None:
        raise AssertionError("revision mismatch must be rejected before provider setup")

    with pytest.raises(ValueError, match="workflow revision differs"):
        run_evaluation(
            prompt_versions=["v1"],
            provider="fake",
            model="offline-test-model",
            limit=1,
            resume=True,
            output_dir=output_dir,
            preflight_attempts=0,
            client_factory=must_not_call,
        )
    assert len(result_path.read_text(encoding="utf-8").splitlines()) == len(original_lines)
    assert first["run_id"] == persisted["run_id"]


def test_duplicate_scenarios_use_isolated_existing_resolution_workflow(tmp_path: Path) -> None:
    records, _, _ = _read_records()
    duplicates = [record for record in records if record["case_type"] == "duplicate_replay"]
    assert len(duplicates) == 4
    for record in duplicates:
        database_path = tmp_path / f"{record['case_id']}.db"
        engine = build_engine(f"sqlite:///{database_path.as_posix()}")
        try:
            initialize_database(engine)
            outcome = _run_duplicate_case(record, create_session_factory(engine))
            assert outcome["dedup_correct"] is True, record["case_id"]
            assert outcome["duplicate_outbound_actions"] == 0
            if record["case_id"] in {"DUP-02", "DUP-03", "DUP-04"}:
                assert outcome["previous_qualification_and_status_preserved"] is True
        finally:
            engine.dispose()


def test_comparison_reports_generate_partial_and_zero_denominator_artifacts(tmp_path: Path) -> None:
    output = tmp_path / "results"
    output.mkdir()
    manifest = {
        "dataset_sha256": "frozen-hash",
        "model": "gemini-3.5-flash-lite",
        "request_budget": 150,
        "run_status": "PARTIAL",
        "requests_used_including_preflight": 3,
    }
    (output / "run_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    comparison = write_comparison_report(output)
    assert comparison["variants"]["v1"]["metrics"]["classification"]["accuracy"] is None
    assert comparison["variants"]["v2"]["metrics"]["classification"]["accuracy"] is None
    report = tmp_path / "evaluation_report.md"
    write_markdown(output, report)
    assert "unavailable" in report.read_text(encoding="utf-8")
    assert (output / "case_comparison.csv").exists()


def test_paired_comparison_uses_only_shared_completed_cases(tmp_path: Path) -> None:
    output = tmp_path / "results"
    output.mkdir()
    (output / "run_manifest.json").write_text(
        json.dumps({"dataset_sha256": "frozen-hash"}), encoding="utf-8"
    )
    v1_rows = [
        {**_row("shared", "HOT", "HOT"), "completed": True},
        {**_row("v1-only", "HOT", "WARM"), "completed": True},
        {**_row("partial", "HOT", None), "completed": False},
    ]
    v2_rows = [{**_row("shared", "HOT", "HOT"), "completed": True}]
    for version, rows in (("v1", v1_rows), ("v2", v2_rows)):
        (output / f"{version}_case_results.jsonl").write_text(
            "".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8"
        )

    report = write_paired_comparison_report(output)

    assert report["paired_case_ids"] == ["shared"]
    assert report["paired_sample_size"] == 1
    assert report["variants"]["v1"]["classification"]["applicable_cases"] == 1
    assert report["variants"]["v2"]["classification"]["applicable_cases"] == 1
    assert "Limited sample" in (output / "paired_case_comparison.md").read_text()


def test_corrected_optout_audit_is_offline_and_separate(tmp_path: Path) -> None:
    manifest = run_offline_optout_audit(tmp_path)

    assert manifest["provider_calls"] == 0
    assert manifest["llm_extraction_calls"] == 0
    assert manifest["prompt_variants_checked"] == ["v1", "v2"]
    assert manifest["paired_rows"] == 4
    assert manifest["results_are_merged_with_live_evaluation"] is False
    result_path = tmp_path / manifest["result_file"]
    assert manifest["workflow_revision_tag"] in result_path.name
    rows = [json.loads(line) for line in result_path.read_text(encoding="utf-8").splitlines()]
    assert all(row["actual"]["opt_out_enforced"] for row in rows)
    assert all(row["actual"]["status"] == "OPTED_OUT" for row in rows)
    assert all(row["actual"]["simulated_action_count"] == 0 for row in rows)
    assert all(not row["actual"]["safety_precheck_missed"] for row in rows)
    assert all(
        not event["evaluation_opt_out_quarantine"] for row in rows for event in row["event_results"]
    )
