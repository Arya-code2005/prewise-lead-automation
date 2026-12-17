from __future__ import annotations

import hashlib
import json

from evaluation.validate_dataset import (
    DATASET_PATH,
    EXPECTED_COUNTS,
    MANIFEST_PATH,
    load_records,
    model_input,
    validate,
)


def test_frozen_dataset_count_categories_and_unique_ids() -> None:
    records, _ = validate()
    assert len(records) == 40
    assert len({record["case_id"] for record in records}) == 40
    assert {
        category: sum(r["primary_category"] == category for r in records)
        for category in EXPECTED_COUNTS
    } == EXPECTED_COUNTS


def test_annotations_ranges_and_explicit_nonclassification_cases() -> None:
    records = load_records()
    for record in records:
        expected = record["expected"]
        assert expected["annotation_rationale"].strip()
        classification = expected["classification"]
        if classification is not None:
            assert classification["applicable"] is True
            assert 0 <= classification["score_min"] <= classification["score_max"] <= 10
            assert classification["label"] in {"HOT", "WARM", "COLD"}
        if record["case_id"] == "COLD-06":
            assert classification is None
            assert expected["extracted"]["opt_out_signal"] is True


def test_references_multiturn_and_replay_expectations() -> None:
    records, _ = validate()
    by_id = {record["case_id"]: record for record in records}
    assert by_id["DUP-02"]["reference_case_ids"] == ["WARM-01"]
    assert by_id["DUP-03"]["reference_case_ids"] == ["NOISY-01"]
    assert len(by_id["AMB-04"]["input"]["events"]) == 2
    assert len(by_id["AMB-05"]["input"]["events"]) == 1
    assert by_id["AMB-05"]["workflow_setup"]["no_response_timeout"] is True
    exact = by_id["DUP-01"]["input"]["events"]
    assert (exact[0]["source"], exact[0]["event_id"]) == (exact[1]["source"], exact[1]["event_id"])
    assert by_id["DUP-01"]["expected"]["workflow"]["duplicate_events"] == 1


def test_synthetic_conventions_and_ground_truth_not_in_model_projection() -> None:
    records, _ = validate()
    for record in records:
        projected = model_input(record)
        assert projected == record["input"]
        assert "expected" not in projected
        assert "workflow_setup" not in projected
        serialized = json.dumps(projected, ensure_ascii=False).lower()
        assert "api_key" not in serialized and "password" not in serialized
        for event in projected["events"]:
            if "email" in event["payload"]:
                assert event["payload"]["email"].endswith("@example.com")


def test_dataset_hash_is_reproducible_and_matches_manifest() -> None:
    _, digest = validate()
    actual = hashlib.sha256(DATASET_PATH.read_bytes()).hexdigest()
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    assert digest == actual == manifest["sha256"]
