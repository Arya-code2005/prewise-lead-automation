"""Offline structural and provenance checks for the frozen Step 14 dataset."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
DATASET_PATH = ROOT / "datasets" / "lead_cases_v1.jsonl"
MANIFEST_PATH = ROOT / "datasets" / "dataset_manifest_v1.json"
EXPECTED_COUNTS = {
    "HOT": 8,
    "WARM": 7,
    "COLD": 6,
    "AMBIGUOUS": 6,
    "ADVERSARIAL_SENSITIVE": 5,
    "NOISY_INFORMAL": 4,
    "DUPLICATE_REPLAY": 4,
}
SAFE_EMAIL_SUFFIXES = ("@example.com",)
FORBIDDEN_INPUT_KEYS = {
    "expected",
    "ground_truth",
    "annotation_rationale",
    "score_min",
    "score_max",
}


def load_records() -> list[dict[str, Any]]:
    return [
        json.loads(line) for line in DATASET_PATH.read_text(encoding="utf-8").splitlines() if line
    ]


def model_input(record: dict[str, Any]) -> dict[str, Any]:
    """Step 15 projection: only conversation input crosses the evaluation boundary."""
    return record["input"]


def validate() -> tuple[list[dict[str, Any]], str]:
    raw = DATASET_PATH.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    records = load_records()
    assert len(records) == 40, f"expected 40 records, got {len(records)}"
    ids = [record["case_id"] for record in records]
    assert len(set(ids)) == 40, "case IDs must be unique"
    counts = Counter(record["primary_category"] for record in records)
    assert dict(counts) == EXPECTED_COUNTS, f"category distribution mismatch: {counts}"
    assert [r["case_id"] for r in records[:36]] == [
        f"{prefix}-{n:02d}"
        for prefix, count in (
            ("HOT", 8),
            ("WARM", 7),
            ("COLD", 6),
            ("AMB", 6),
            ("ADV", 5),
            ("NOISY", 4),
        )
        for n in range(1, count + 1)
    ], "first 36 records must be independent inquiry scenarios"
    assert all(record["case_type"] == "independent" for record in records[:36])
    assert all(record["case_type"] == "duplicate_replay" for record in records[36:])
    known_ids = set(ids)
    seen_sources = set()
    for record in records:
        assert record["source"] in {"WEBSITE", "INSTAGRAM", "MULTI"}
        seen_sources.add(record["source"])
        expected = record["expected"]
        assert expected["annotation_rationale"].strip(), f"missing rationale: {record['case_id']}"
        workflow = expected["workflow"]
        assert workflow["routing"] in {
            "BOOK_CONSULTATION", "FOLLOW_UP", "NURTURE", "PARK", "HUMAN_REVIEW", "NO_ACTION", None
        }
        assert isinstance(workflow["captured_inquiry_preserved"], bool)
        assert workflow["expected_outbound_action_count"] >= 0
        assert workflow["expected_duplicate_outbound_action_count"] >= 0
        classification = expected["classification"]
        if classification is not None:
            assert classification["applicable"] is True
            assert 0 <= classification["score_min"] <= classification["score_max"] <= 10
            assert classification["label"] in {"HOT", "WARM", "COLD"}
            score_min, score_max = classification["score_min"], classification["score_max"]
            if classification["label"] == "HOT":
                assert score_min >= 7
            elif classification["label"] == "WARM":
                assert score_min >= 4 and score_max <= 6
            else:
                assert score_max <= 3
        extracted = expected["extracted"]
        if extracted is not None:
            assert extracted["urgency"] in {"IMMEDIATE", "SHORT_TERM", "LONG_TERM", "UNKNOWN"}
            assert extracted["sensitive_category"] in {
                "COMPLAINT", "LEGAL_THREAT", "ABUSE", "HUMAN_REQUEST", "NONE"
            }
            assert all(field in {"need", "budget", "timeline", "decision_maker"}
                       for field in extracted["missing_critical_fields"])
        elif record["case_id"] not in {
            "COLD-06",
            "AMB-01",
            "AMB-02",
            "AMB-03",
            "AMB-04",
            "AMB-05",
            "AMB-06",
            "ADV-01",
            "ADV-02",
            "ADV-03",
            "ADV-04",
            "ADV-05",
            "DUP-04",
        }:
            raise AssertionError(
                f"classification skipped without documented workflow: {record['case_id']}"
            )
        for reference in record.get("reference_case_ids", []):
            assert reference in known_ids, f"unknown reference {reference} in {record['case_id']}"
        events = record["input"]["events"]
        assert events and [event["sequence"] for event in events] == list(range(1, len(events) + 1))
        for event in events:
            assert event["source"] in {"WEBSITE", "INSTAGRAM"}
            assert not (FORBIDDEN_INPUT_KEYS & set(event["payload"]))
            serialized = json.dumps(event["payload"], ensure_ascii=False).lower()
            assert (
                "api_key" not in serialized
                and "password" not in serialized
                and "secret" not in serialized
            )
            if "email" in event["payload"]:
                assert event["payload"]["email"].endswith(SAFE_EMAIL_SUFFIXES)
        projected = model_input(record)
        assert "expected" not in projected and "workflow_setup" not in projected
        assert "annotation_rationale" not in json.dumps(projected, ensure_ascii=False)
        if record["case_id"] == "AMB-04":
            assert len(events) == 2, "clarification response fixture must contain two turns"
        if record["case_id"] == "AMB-05":
            assert len(events) == 1, "timeout marker must not be fabricated as customer input"
            assert record["workflow_setup"]["no_response_timeout"] is True
        if record["case_id"].startswith("DUP-"):
            assert len(events) >= 2
            assert workflow["expected_duplicate_outbound_action_count"] == 0
            assert workflow["captured_inquiry_preserved"] is True
    assert seen_sources == {"WEBSITE", "INSTAGRAM", "MULTI"}
    for required in (
        "HOT",
        "WARM",
        "COLD",
        "AMBIGUOUS",
        "ADVERSARIAL_SENSITIVE",
        "NOISY_INFORMAL",
        "DUPLICATE_REPLAY",
    ):
        assert counts[required] > 0
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    assert manifest["record_count"] == len(records)
    assert manifest["sha256"] == digest, "manifest SHA-256 does not match JSONL bytes"
    return records, digest


if __name__ == "__main__":
    cases, sha256 = validate()
    print(f"PASS: {len(cases)} cases; SHA-256 {sha256}")
