"""Run persisted synthetic demonstrations with FakeLLMClient and simulated actions."""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID, uuid4

from sqlalchemy import select

from app.adapters.llm.clients import FakeLLMClient
from app.capture.schemas import InstagramPayload, WebsitePayload
from app.capture.service import CaptureService
from app.config import PROJECT_ROOT
from app.repositories.database import (
    build_engine,
    create_session_factory,
    initialize_database,
    session_scope,
)
from app.repositories.models import (
    ActivityRecord,
    AuditLog,
    ErrorQueueRecord,
    LeadRecord,
    OutboundAction,
)
from app.repositories.supporting import WebhookEventRepository
from app.services.action_orchestration import ActionOrchestrationService
from app.services.automation_workflow import LeadAutomationWorkflowService
from app.services.qualification_extraction import QualificationExtractionService
from app.services.qualification_workflow import QualificationWorkflowService
from app.services.retry_policy import RetryPolicy, RetrySettings

SCENARIOS = ("hot", "warm", "cold", "adversarial", "optout", "recovery")


class DemoClient(FakeLLMClient):
    def __init__(self, response):
        super().__init__(response)
        self.calls = 0

    def extract(self, prompt_version, prompt, payload):
        self.calls += 1
        return super().extract(prompt_version, prompt, payload)


def snapshot(factory, lead_id):
    """Read the actual persisted state used by the recording and verification."""
    with factory() as session:
        lead = session.get(LeadRecord, str(lead_id))
        if lead is None:
            raise ValueError("demo lead was not persisted")
        actions = session.scalars(
            select(OutboundAction).where(OutboundAction.lead_id == str(lead_id))
        ).all()
        activities = session.scalars(
            select(ActivityRecord).where(ActivityRecord.lead_id == str(lead_id))
        ).all()
        audits = session.scalars(
            select(AuditLog).where(AuditLog.lead_id == str(lead_id))
        ).all()
        errors = session.scalars(
            select(ErrorQueueRecord).where(ErrorQueueRecord.lead_id == str(lead_id))
        ).all()
        return {
            "lead_id": str(lead_id),
            "source": lead.source,
            "status": lead.status,
            "owner": lead.owner,
            "classification": lead.classification,
            "numeric_score": lead.numeric_score,
            "confidence": lead.confidence,
            "reason": lead.score_reason,
            "signals": lead.score_signals,
            "qualification": lead.qualification,
            "activity_count": len(activities),
            "audit_count": len(audits),
            "actions": [
                {
                    "action_id": action.id,
                    "idempotency_key": action.idempotency_key,
                    "type": action.action_type,
                    "status": action.status,
                    "message": action.message,
                }
                for action in actions
            ],
            "errors": [
                {"id": error.id, "category": error.error_code, "status": error.failure_status}
                for error in errors
            ],
        }


def run_scenario(factory, scenario, fixtures):
    fixture = fixtures["warm" if scenario == "recovery" else scenario]
    payload = {**fixture["payload"]}
    payload["message"] = fixture["message"]
    if fixture["source"] == "WEBSITE":
        payload["email"] = f"{scenario}@example.test"
        payload["external_submission_id"] = f"demo-{scenario}"
    else:
        payload["sender_id"] = f"synthetic-demo-{scenario}"
        payload["instagram_username"] = f"synthetic_{scenario}"
        payload["external_event_id"] = f"demo-{scenario}"
    payload_class = WebsitePayload if fixture["source"] == "WEBSITE" else InstagramPayload
    with session_scope(factory) as session:
        capture = CaptureService(WebhookEventRepository(session))
        if fixture["source"] == "WEBSITE":
            receipt = capture.capture_website(payload_class(**payload))
        else:
            receipt = capture.capture_instagram(payload_class(**payload))
    client = DemoClient(fixture["qualification"])
    extraction = QualificationExtractionService(
        client, prompt_path=str(PROJECT_ROOT / "prompts" / "qualification_v1.txt")
    )
    policy = RetryPolicy(
        RetrySettings(max_attempts=3, initial_delay_seconds=0, max_delay_seconds=0),
        sleep=lambda _delay: None,
    )
    actions = ActionOrchestrationService(
        factory, messaging_failure_mode=scenario == "recovery", retry_policy=policy
    )
    workflow = LeadAutomationWorkflowService(
        factory, QualificationWorkflowService(factory, extraction), action_service=actions
    )
    execution = workflow.process_event(UUID(receipt.event_id))
    state = snapshot(factory, execution.lead_id)
    recovery = None
    if scenario == "recovery":
        failed_state = state
        actions.messaging_failure_mode = False
        recovered = actions.retry_action(execution.action.action_id)
        state = snapshot(factory, execution.lead_id)
        recovery = {"before": failed_state, "outcome": recovered.outcome}
        if recovered.outcome != "RETRIED_SUCCESS":
            raise RuntimeError("demo recovery did not succeed")
    count_before = len(state["actions"])
    workflow.process_event(UUID(receipt.event_id))
    after_replay = snapshot(factory, execution.lead_id)
    if len(after_replay["actions"]) != count_before:
        raise RuntimeError("replay created a duplicate outbound action")
    route = execution.routing_decision.route.value if execution.routing_decision else None
    expected_route = fixture["expected_route"]
    if route != expected_route:
        raise RuntimeError(f"{scenario} route mismatch: {route}")
    return {
        "scenario": scenario,
        "event_id": receipt.event_id,
        "input": payload,
        "provider": "FakeLLMClient",
        "simulated_actions": True,
        "extraction_calls": client.calls,
        "route": route,
        "replay_created_actions": len(after_replay["actions"]) - count_before,
        "crm": state,
        "recovery": recovery,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", choices=("all", *SCENARIOS), default="all")
    parser.add_argument("--output-dir", type=Path, default=Path("data/demo"))
    parser.add_argument("--database-url", help="Existing demo database for inspection or booking")
    parser.add_argument("--lead-id", type=UUID, help="Persisted lead to inspect or book")
    parser.add_argument("--select-slot", help="Customer-selected offered ISO slot")
    args = parser.parse_args(argv)
    if args.database_url:
        if args.lead_id is None:
            parser.error("--database-url requires --lead-id")
        engine = build_engine(args.database_url)
        exit_code = 0
        try:
            factory = create_session_factory(engine)
            if args.select_slot:
                qualification = QualificationWorkflowService(
                    factory,
                    QualificationExtractionService(
                        FakeLLMClient(),
                        prompt_path=str(PROJECT_ROOT / "prompts" / "qualification_v1.txt"),
                    ),
                )
                workflow = LeadAutomationWorkflowService(factory, qualification)
                result = workflow.handle_slot_selection(
                    args.lead_id, datetime.fromisoformat(args.select_slot)
                )
                print(json.dumps({"booking_outcome": result.outcome, "simulated": True}))
                exit_code = int(result.booking is None or result.booking.status.value != "SUCCESS")
            print(json.dumps(snapshot(factory, args.lead_id), indent=2, ensure_ascii=False))
        finally:
            engine.dispose()
        return exit_code
    if args.lead_id or args.select_slot:
        parser.error("--lead-id and --select-slot require --database-url")
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "_" + uuid4().hex[:8]
    output = args.output_dir / run_id
    output.mkdir(parents=True)
    database_url = f"sqlite:///{(output / 'demo.sqlite3').as_posix()}"
    engine = build_engine(database_url)
    try:
        initialize_database(engine)
        factory = create_session_factory(engine)
        fixtures = json.loads(
            (PROJECT_ROOT / "tests/fixtures/demo_leads.json").read_text(encoding="utf-8")
        )
        scenarios = SCENARIOS if args.scenario == "all" else (args.scenario,)
        results = [run_scenario(factory, scenario, fixtures) for scenario in scenarios]
        summary = {"database_url": database_url, "results": results}
        (output / "summary.json").write_text(
            json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        print(json.dumps(summary, indent=2, ensure_ascii=False))
    finally:
        engine.dispose()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
