import json
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.exc import OperationalError

from app import demo_ui
from app.repositories.database import build_engine, create_session_factory, initialize_database
from app.repositories.models import LeadRecord, OutboundAction, WebhookEvent


def demo_client(monkeypatch, tmp_path):
    engine = build_engine(f"sqlite:///{(tmp_path / 'browser-demo.sqlite3').as_posix()}")
    initialize_database(engine)
    factory = create_session_factory(engine)
    monkeypatch.setattr(demo_ui, "DemoSessionFactory", factory)
    application = FastAPI()
    application.include_router(demo_ui.router)
    return TestClient(application), factory, engine


def capture_and_process(client, scenario, **extra):
    captured = client.post("/api/demo/capture", json={"scenario": scenario, **extra})
    assert captured.status_code == 202, captured.text
    receipt = captured.json()
    assert receipt["workflow_started"] is False
    processed = client.post(
        "/api/demo/process", json={"scenario": scenario, "event_id": receipt["event_id"]}
    )
    assert processed.status_code == 201, processed.text
    return receipt, processed.json()


def test_demo_ui_capture_then_process_uses_actual_isolated_workflow(monkeypatch, tmp_path):
    client, factory, engine = demo_client(monkeypatch, tmp_path)
    try:
        page = client.get("/demo")
        assert page.status_code == 200
        assert "OFFLINE DEMO" in page.text
        assert "function clearWorkflowOutput(message)" in page.text
        assert "lastProcessed=null" in page.text

        receipt, result = capture_and_process(
            client, "hot", name="Taylor Example", email="taylor@example.test"
        )
        assert receipt["lead_id"] == result["lead_id"]
        assert result["provider"].startswith("FakeLLMClient")
        assert result["route"] == "BOOK_CONSULTATION"
        assert result["lead"]["classification"] == "HOT"
        assert result["lead"]["offered_slots"]
        invitation = next(
            action
            for action in result["lead"]["actions"]
            if action["type"] == "MESSAGE_HOT_INVITATION"
        )
        assert result["lead"]["offered_slots"][0] in invitation["message"]["content"]

        slot = result["lead"]["offered_slots"][0]
        booking = client.post("/api/demo/book", json={"lead_id": result["lead_id"], "slot": slot})
        assert booking.status_code == 200, booking.text
        assert booking.json()["simulated"] is True
        assert booking.json()["lead"]["status"] == "BOOKED"
        assert any(a["type"] == "CALENDAR_BOOKING" for a in booking.json()["lead"]["actions"])
        repeated = client.post("/api/demo/book", json={"lead_id": result["lead_id"], "slot": slot})
        assert repeated.status_code == 200, repeated.text
        assert repeated.json()["lead"]["status"] == "BOOKED"

        with factory() as session:
            assert session.scalar(select(LeadRecord).where(LeadRecord.id == result["lead_id"]))
            count = session.scalar(
                select(func.count())
                .select_from(OutboundAction)
                .where(OutboundAction.action_type == "CALENDAR_BOOKING")
            )
            assert count == 1
    finally:
        engine.dispose()


def test_opt_out_demo_has_no_outbound_actions_and_recovery_uses_existing_queue(
    monkeypatch, tmp_path
):
    client, factory, engine = demo_client(monkeypatch, tmp_path)
    try:
        _, opt_out = capture_and_process(client, "optout", email="casey@example.test")
        assert opt_out["lead"]["status"] == "OPTED_OUT"
        assert opt_out["lead"]["actions"] == []

        _, recovery = capture_and_process(client, "recovery", username="synthetic_retry")
        failed = [action for action in recovery["lead"]["actions"] if action["status"] == "FAILED"]
        assert len(failed) == 1
        errors = client.get("/api/demo/errors").json()
        error = next(item for item in errors if item["action_id"] == failed[0]["id"])
        assert error["status"] == "PENDING"
        retried = client.post(f"/api/demo/errors/{failed[0]['id']}/retry")
        assert retried.status_code == 200
        assert retried.json()["outcome"] == "RETRIED_SUCCESS"

        with factory() as session:
            lead = session.get(LeadRecord, opt_out["lead_id"])
            assert lead.opted_out
    finally:
        engine.dispose()


def test_replay_and_review_routes_read_persisted_demo_records(monkeypatch, tmp_path):
    client, _factory, engine = demo_client(monkeypatch, tmp_path)
    try:
        receipt, result = capture_and_process(client, "adversarial")
        assert result["lead"]["status"] == "HANDED_OVER"
        assert result["lead"]["actions"] == []
        reviews = client.get("/api/demo/reviews").json()
        assert any(item["id"] == result["lead_id"] for item in reviews)

        replay = client.post(
            f"/api/demo/leads/{result['lead_id']}/replay?event_id={receipt['event_id']}"
        )
        assert replay.status_code == 200
        assert replay.json()["duplicate"] is True
        assert len(replay.json()["lead"]["actions"]) == 0
    finally:
        engine.dispose()


def test_demo_clarification_reply_reuses_identity_and_preserves_known_need(monkeypatch, tmp_path):
    client, _factory, engine = demo_client(monkeypatch, tmp_path)
    try:
        receipt, first = capture_and_process(
            client, "ambiguous", name="Jordan Example", email="jordan@example.test"
        )
        lead = first["lead"]
        assert lead["status"] == "AWAITING_CLARIFICATION"
        assert lead["qualification"]["need"] == "website redesign"
        assert any(item["type"] == "CLARIFICATION_REQUESTED" for item in lead["activities"])

        reply = client.post(
            "/api/demo/reply",
            json={
                "lead_id": receipt["lead_id"],
                "message": "Budget 25000 USD, next month, and I make the decision.",
            },
        )
        assert reply.status_code == 200, reply.text
        result = reply.json()
        assert result["lead_id"] == receipt["lead_id"]
        assert result["lead"]["qualification"]["need"] == "website redesign"
        assert result["lead"]["qualification"]["budget_amount"] == "25000"
    finally:
        engine.dispose()


def test_demo_safety_examples_have_no_automated_actions(monkeypatch, tmp_path):
    client, _factory, engine = demo_client(monkeypatch, tmp_path)
    try:
        for scenario in (
            "adversarial",
            "discount",
            "legal",
            "human",
            "low_confidence",
            "optout",
        ):
            _, result = capture_and_process(client, scenario)
            assert result["lead"]["actions"] == []
            if scenario == "optout":
                assert result["lead"]["status"] == "OPTED_OUT"
            else:
                assert result["lead"]["status"] == "HANDED_OVER"
    finally:
        engine.dispose()


def test_evaluation_panel_data_comes_from_recorded_artifacts(monkeypatch, tmp_path):
    root = tmp_path / "evaluation"
    results = root / "results"
    live = results / "continuation_dec18_live"
    offline = results / "continuation_dec18_offline"
    dataset = root / "datasets" / "lead_cases_v1.jsonl"
    for directory in (live, offline, dataset.parent):
        directory.mkdir(parents=True)

    def write_json(path, value):
        path.write_text(json.dumps(value), encoding="utf-8")

    def write_jsonl(path, values):
        path.write_text("".join(json.dumps(value) + "\n" for value in values), encoding="utf-8")

    write_jsonl(dataset, [{"case": "a"}, {"case": "b"}, {"case": "c"}])
    write_json(results / "request_ledger.json", {"requests_used": 17, "maximum": 40})
    write_json(live / "run_manifest.json", {"variants": {"v1": {"completed_cases": 2}}})
    write_json(live / "paired_case_comparison.json", {"paired_sample_size": 1})
    write_json(offline / "offline_dedup_audit_manifest.json", {"scenario_count": 2})
    write_jsonl(offline / "offline_dedup_audit.jsonl", [{"evaluation_verdict": "PASS"}] * 2)
    write_jsonl(
        offline / "optout_policy_1021fe457824_offline.jsonl",
        [
            {"actual": {"opt_out_enforced": True}, "evaluation_verdict": "PASS"},
            {"actual": {"opt_out_enforced": True}, "evaluation_verdict": "FAIL"},
        ],
    )
    monkeypatch.setattr(demo_ui, "PROJECT_ROOT", tmp_path)
    client = TestClient(FastAPI())
    client.app.include_router(demo_ui.router)
    response = client.get("/api/demo/evaluation")
    assert response.status_code == 200
    summary = response.json()["summary"]
    assert summary["dataset_cases"] == 3
    assert summary["live_completed"] == 2
    assert summary["paired_cases"] == 1
    assert summary["ledger_used"] == 17
    assert summary["ledger_maximum"] == 40
    assert summary["ledger_remaining"] == 23
    assert summary["dedup_audit_pass_verdicts"] == 2
    assert summary["optout_enforced"] == summary["optout_enforced_total"] == 2
    assert summary["optout_composite_pass"] == 1
    assert summary["optout_composite_fail"] == 1


def test_evaluation_panel_reports_recorded_request_ledger():
    ledger_path = demo_ui.PROJECT_ROOT / "evaluation/results/request_ledger.json"
    ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
    app = FastAPI()
    app.include_router(demo_ui.router)
    with TestClient(app) as client:
        response = client.get("/api/demo/evaluation")
    assert response.status_code == 200
    data = response.json()
    assert data["ledger"] == ledger
    assert data["summary"]["ledger_used"] == ledger["requests_used"]
    assert data["summary"]["ledger_maximum"] == ledger["maximum"]
    assert data["summary"]["ledger_remaining"] == max(
        0, ledger["maximum"] - ledger["requests_used"]
    )


def test_action_view_masks_contact_values_without_corrupting_offered_slots():
    slot = "2027-01-05T10:00:00+00:00"
    value = {
        "content": f"Choose {slot}; contact +1 555 010 2040 or taylor@example.test",
        "offered_slots": [slot],
    }
    result = demo_ui._redact_demo_action(value)
    assert slot in result["content"]
    assert result["offered_slots"] == [slot]
    assert "[REDACTED_PHONE]" in result["content"]
    assert "[REDACTED_EMAIL]" in result["content"]


def test_safety_terminated_workflows_show_skipped_stages_and_known_safety_state():
    page = demo_ui.UI_PATH.read_text(encoding="utf-8")

    assert "const safetyStopped=!qualificationCompleted&&" in page
    assert "safetyStopped?'skipped'" in page
    assert "'Opt-out enforced; extraction skipped'" in page
    assert "'Safety review required; extraction skipped'" in page
    assert "state==='skipped'?'skipped':''" in page
    assert "slotButtons.forEach(button=>button.disabled=true)" in page
    assert "b.textContent='Retrying…'" in page
    assert "b.closest('.card').append(message)" in page


def test_concurrent_duplicate_capture_creates_one_event_and_lead(monkeypatch, tmp_path):
    client, factory, engine = demo_client(monkeypatch, tmp_path)
    try:
        capture_barrier = Barrier(2)
        payload = {
            "scenario": "hot",
            "external_event_id": "concurrent-demo-event",
            "email": "concurrent@example.test",
        }

        def capture(_index):
            capture_barrier.wait(timeout=10)
            return client.post("/api/demo/capture", json=payload)

        with ThreadPoolExecutor(max_workers=2) as pool:
            capture_responses = list(pool.map(capture, range(2)))

        assert sorted(response.status_code for response in capture_responses) == [202, 409]
        receipt = next(
            response.json() for response in capture_responses if response.status_code == 202
        )
        with factory() as session:
            lead_count = session.scalar(select(func.count()).select_from(LeadRecord))
            event_count = session.scalar(select(func.count()).select_from(WebhookEvent))
            stored_event = session.get(WebhookEvent, receipt["event_id"])
        assert (lead_count, event_count) == (1, 1)
        assert stored_event.lead_id == receipt["lead_id"]
    finally:
        engine.dispose()


def test_booking_database_lock_returns_sanitized_503(monkeypatch, tmp_path):
    client, factory, engine = demo_client(monkeypatch, tmp_path)
    try:
        _receipt, result = capture_and_process(
            client, "hot", name="Taylor Example", email="booking-lock@example.test"
        )
        slot = result["lead"]["offered_slots"][0]

        class LockedBookingService:
            def handle_slot_selection(self, *_args):
                raise OperationalError(
                    "reserve booking",
                    {},
                    RuntimeError("database is locked; api_key=synthetic-secret-value"),
                )

        monkeypatch.setattr(demo_ui, "_workflow", lambda *_args: (LockedBookingService(), None))
        response = client.post(
            "/api/demo/book", json={"lead_id": result["lead_id"], "slot": slot}
        )

        assert response.status_code == 503
        assert "database is temporarily busy" in response.json()["detail"]
        assert "synthetic-secret-value" not in response.text
        with factory() as session:
            assert (
                session.scalar(
                    select(func.count())
                    .select_from(OutboundAction)
                    .where(OutboundAction.action_type == "CALENDAR_BOOKING")
                )
                == 0
            )
    finally:
        engine.dispose()


def test_demo_capture_rejects_duplicate_external_event_ids_and_blank_messages(
    monkeypatch, tmp_path
):
    client, _factory, engine = demo_client(monkeypatch, tmp_path)
    try:
        payload = {
            "scenario": "hot",
            "external_event_id": "repeat-demo-event",
            "email": "taylor@example.test",
        }
        first = client.post("/api/demo/capture", json=payload)
        assert first.status_code == 202, first.text
        duplicate = client.post("/api/demo/capture", json=payload)
        assert duplicate.status_code == 409
        invalid = client.post(
            "/api/demo/capture",
            json={"scenario": "hot", "message": ""},
        )
        assert invalid.status_code == 422
    finally:
        engine.dispose()
