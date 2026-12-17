"""Run one synthetic lead through capture and local workflow actions."""

import argparse
import json
from uuid import UUID

from app.adapters.llm.clients import FakeLLMClient
from app.adapters.llm.factory import create_llm_client
from app.capture.schemas import WebsitePayload
from app.capture.service import CaptureService
from app.repositories.database import (
    build_engine,
    create_session_factory,
    initialize_database,
    session_scope,
)
from app.repositories.models import OutboundAction
from app.repositories.supporting import WebhookEventRepository
from app.services.automation_workflow import LeadAutomationWorkflowService
from app.services.qualification_extraction import QualificationExtractionService
from app.services.qualification_workflow import QualificationWorkflowService


def sample_qualification(scenario: str) -> dict:
    common = {
        "need": "e-commerce website redesign",
        "budget_text": "25000 USD",
        "budget_amount": "25000",
        "currency": "USD",
        "timeline": "next month",
        "decision_maker": True,
        "company": "Synthetic Demo Co",
        "consultation_requested": True,
        "evidence": [
            {"field_name": "need", "source_text": "e-commerce website redesign"},
            {"field_name": "budget", "source_text": "25000 USD"},
            {"field_name": "timeline", "source_text": "next month"},
            {"field_name": "decision_maker", "source_text": "I make the decision"},
            {"field_name": "company", "source_text": "Synthetic Demo Co"},
            {"field_name": "consultation", "source_text": "I want a consultation"},
        ],
    }
    if scenario == "ambiguous":
        return {"need": "website redesign"}
    if scenario == "sensitive":
        common["sensitive_category"] = "COMPLAINT"
    elif scenario == "warm":
        common.update(
            {
                "budget_amount": None,
                "budget_text": "small budget",
                "timeline": "next year",
                "urgency": "LONG_TERM",
                "consultation_requested": False,
                "company": None,
                "evidence": common["evidence"][:4],
            }
        )
    elif scenario == "cold":
        common.update(
            {
                "need": "job application",
                "budget_amount": None,
                "budget_text": "no budget",
                "timeline": "next year",
                "urgency": "LONG_TERM",
                "decision_maker": False,
                "consultation_requested": False,
                "evidence": [
                    {"field_name": "need", "source_text": "job application"},
                    {"field_name": "timeline", "source_text": "next year"},
                ],
            }
        )
    return common


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--provider", choices=("fake", "gemini"), default="fake", help="LLM provider"
    )
    parser.add_argument(
        "--scenario",
        choices=("hot", "warm", "cold", "ambiguous", "sensitive"),
        default="hot",
        help="Synthetic demonstration path",
    )
    parser.add_argument(
        "--database-url",
        default=None,
        help="Optional isolated SQLite URL, for example sqlite:///./data/step11_demo.db",
    )
    parser.add_argument("--lead-id", help="Existing lead UUID for explicit slot selection")
    parser.add_argument("--select-slot", help="Explicit offered slot ISO timestamp")
    parser.add_argument("--event-id", help="Process an already captured event UUID")
    args = parser.parse_args()

    engine = build_engine(args.database_url)
    try:
        initialize_database(engine)
        factory = create_session_factory(engine)
        client = create_llm_client(args.provider)
        if isinstance(client, FakeLLMClient):
            client._response = sample_qualification(args.scenario)
        extraction = QualificationExtractionService(client)
        qualification_workflow = QualificationWorkflowService(factory, extraction)
        workflow = LeadAutomationWorkflowService(factory, qualification_workflow)
        if args.select_slot:
            if not args.lead_id:
                parser.error("--select-slot requires --lead-id")
            from datetime import datetime

            booking = workflow.handle_slot_selection(
                UUID(args.lead_id),
                datetime.fromisoformat(args.select_slot),
                UUID(args.event_id) if args.event_id else None,
            )
            print(
                json.dumps(
                    {
                        "lead_id": args.lead_id,
                        "booking_outcome": booking.outcome,
                        "booking_status": booking.booking.status.value if booking.booking else None,
                        "confirmation_status": (
                            booking.confirmation.status.value if booking.confirmation else None
                        ),
                        "simulated": True,
                    },
                    indent=2,
                )
            )
            return 0
        if args.event_id:
            event_id = UUID(args.event_id)
        else:
            sample_messages = {
                "hot": "Need an e-commerce website redesign, budget 25000 USD, next month.",
                "warm": "Need website service with a small budget, perhaps next year.",
                "cold": "This is a job application; I have no budget and no near-term timeline.",
                "ambiguous": "I may need a site, but I am still deciding.",
                "sensitive": "I need a website redesign and want to make a complaint.",
            }
            payload = WebsitePayload(
                message=sample_messages[args.scenario],
                name="Taylor Example",
                email="taylor@example.test",
            )
            with session_scope(factory) as session:
                receipt = CaptureService(WebhookEventRepository(session)).capture_website(payload)
            event_id = UUID(receipt.event_id)
        result = workflow.process_event(event_id)
        offered_slots = []
        if result.action:
            with session_scope(factory) as session:
                action = session.get(OutboundAction, str(result.action.action_id))
                if action and action.message:
                    stored = json.loads(action.message)
                    offered_slots = stored.get("offered_slots", [])
        summary = {
            "event_id": str(result.event_id),
            "lead_id": str(result.lead_id) if result.lead_id else None,
            "qualification_outcome": result.qualification_outcome,
            "route": result.routing_decision.route.value if result.routing_decision else None,
            "action_status": result.action.status.value if result.action else None,
            "action_type": result.action.action_type.value if result.action else None,
            "simulated": True,
            "provider": args.provider,
            "offered_simulated_slots": offered_slots,
        }
        print(json.dumps(summary, indent=2))
        return 0
    finally:
        engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
