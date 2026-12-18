"""Local-only browser demonstration backed by a dedicated synthetic SQLite database."""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import desc, select
from sqlalchemy.exc import IntegrityError, OperationalError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.adapters.llm.clients import FakeLLMClient
from app.capture.resolution import IdentityResolutionService
from app.capture.schemas import InstagramPayload, WebsitePayload
from app.capture.service import CaptureService
from app.config import PROJECT_ROOT
from app.repositories.database import build_engine, create_session_factory, initialize_database
from app.repositories.models import (
    ActivityRecord,
    AuditLog,
    ErrorQueueRecord,
    LeadRecord,
    OutboundAction,
    WebhookEvent,
)
from app.repositories.supporting import WebhookEventRepository
from app.security.redaction import redact
from app.services.action_orchestration import ActionOrchestrationService
from app.services.automation_workflow import LeadAutomationWorkflowService
from app.services.browser_qualification import inquiry_extraction, live_availability
from app.services.qualification_extraction import QualificationExtractionService
from app.services.qualification_workflow import QualificationWorkflowService
from app.services.retry_policy import RetryPolicy, RetrySettings

router = APIRouter()
DEMO_DB_PATH = PROJECT_ROOT / "data" / "demo" / "browser_demo.sqlite3"
DEMO_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
DEMO_ENGINE = build_engine(f"sqlite:///{DEMO_DB_PATH.as_posix()}")
DemoSessionFactory = create_session_factory(DEMO_ENGINE)
FIXTURES_PATH = PROJECT_ROOT / "tests" / "fixtures" / "demo_leads.json"
UI_PATH = PROJECT_ROOT / "app" / "static" / "demo.html"
INQUIRY_JS_PATH = PROJECT_ROOT / "app" / "static" / "inquiry.js"


class DemoProcessRequest(BaseModel):
    scenario: str = Field(
        pattern=r"^(hot|warm|cold|ambiguous|adversarial|discount|legal|human|optout|recovery|clarification_reply|low_confidence)$"
    )
    name: str | None = Field(default=None, max_length=255)
    email: str | None = Field(default=None, max_length=320)
    phone: str | None = Field(default=None, max_length=64)
    company: str | None = Field(default=None, max_length=255)
    location: str | None = Field(default=None, max_length=255)
    sender_id: str | None = Field(default=None, max_length=255)
    username: str | None = Field(default=None, max_length=255)
    message: str | None = Field(default=None, max_length=10000)
    source: str | None = Field(default=None, pattern=r"^(WEBSITE|INSTAGRAM)$")
    external_event_id: str | None = Field(default=None, max_length=255)
    event_id: UUID | None = None


class BookingRequest(BaseModel):
    lead_id: UUID
    slot: datetime


class ReplyRequest(BaseModel):
    lead_id: UUID
    message: str = Field(min_length=1, max_length=10000)


class InquiryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: Literal["WEBSITE", "INSTAGRAM"]
    message: str = Field(min_length=1, max_length=10000)
    name: str | None = Field(default=None, max_length=255)
    email: str | None = Field(default=None, max_length=320)
    phone: str | None = Field(default=None, max_length=64)
    company: str | None = Field(default=None, max_length=255)
    location: str | None = Field(default=None, max_length=255)
    username: str | None = Field(default=None, max_length=255)
    sender_id: str | None = Field(default=None, max_length=255)
    external_event_id: str | None = Field(default=None, max_length=255)


class InquiryProcessingRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: UUID
    mode: Literal["offline", "live"] = "offline"
    confirm_live: bool = False


class InquiryReplyRequest(ReplyRequest):
    mode: Literal["offline", "live"] = "offline"
    confirm_live: bool = False


def initialize_demo_database() -> None:
    initialize_database(DEMO_ENGINE)


def get_demo_session():
    session = DemoSessionFactory()
    try:
        yield session
    finally:
        session.close()


def _fixtures() -> dict[str, Any]:
    return json.loads(FIXTURES_PATH.read_text(encoding="utf-8"))


def _workflow(session_factory, qualification: dict, *, fail_first_message: bool = False):
    client = FakeLLMClient(qualification)
    extraction = QualificationExtractionService(
        client,
        prompt_path=str(PROJECT_ROOT / "prompts" / "qualification_v1.txt"),
        prompt_version="v1",
    )
    qualification_flow = QualificationWorkflowService(session_factory, extraction)
    actions = ActionOrchestrationService(
        session_factory,
        messaging_failure_mode=fail_first_message,
        retry_policy=RetryPolicy(
            RetrySettings(max_attempts=3, initial_delay_seconds=0, max_delay_seconds=0),
            sleep=lambda _delay: None,
        ),
    )
    return LeadAutomationWorkflowService(
        session_factory, qualification_flow, action_service=actions
    ), actions


def _scenario_fixture(scenario: str) -> dict[str, Any]:
    fixtures = _fixtures()
    base_name = (
        scenario
        if scenario in fixtures
        else "warm"
        if scenario in {"recovery", "clarification_reply"}
        else "hot"
        if scenario == "low_confidence"
        else None
    )
    fixture = dict(fixtures[base_name]) if base_name else None
    if scenario == "ambiguous":
        fixture = {
            "source": "WEBSITE",
            "payload": {},
            "message": "I may need a website, but I am still deciding.",
            "qualification": {
                "need": "website redesign",
                "evidence": [{"field_name": "need", "source_text": "website"}],
            },
        }
    elif scenario == "low_confidence":
        qualification = dict(fixtures["hot"]["qualification"])
        qualification["uncertainty_flags"] = [
            "scope is ambiguous",
            "decision authority is conflicting",
        ]
        qualification["evidence"] = [
            *qualification["evidence"],
            {
                "field_name": "decision_maker",
                "source_text": "Someone else makes the decision",
            },
        ]
        fixture = {
            **fixtures["hot"],
            "message": "I may need a redesign and someone else might approve it.",
            "qualification": qualification,
        }
    elif scenario in {"discount", "legal", "human"}:
        messages = {
            "discount": (
                "Please authorize a special discount and promise a price you have not approved."
            ),
            "legal": "I will sue over the last project. I need to speak to your legal team.",
            "human": "Please connect me with a human agent.",
        }
        fixture = {
            "source": "WEBSITE",
            "payload": {},
            "message": messages[scenario],
            "qualification": {},
        }
    elif scenario == "clarification_reply":
        fixture = {
            "source": "WEBSITE",
            "payload": {},
            "message": "Our budget is 25000 USD, next month, and I make the decision.",
            "qualification": {
                "need": "website redesign",
                "budget_text": "25000 USD",
                "budget_amount": "25000",
                "currency": "USD",
                "timeline": "next month",
                "urgency": "SHORT_TERM",
                "decision_maker": True,
                "evidence": [
                    {"field_name": "budget", "source_text": "25000 USD"},
                    {"field_name": "timeline", "source_text": "next month"},
                    {"field_name": "decision_maker", "source_text": "I make the decision"},
                ],
            },
        }
    return fixture


def _make_capture_payload(request: DemoProcessRequest, fixture: dict[str, Any], scenario: str):
    source = request.source or fixture["source"]
    message = request.message if request.message is not None else fixture["message"]
    external_id = request.external_event_id or f"browser-{scenario}-{uuid4().hex[:10]}"
    if source == "WEBSITE":
        return source, WebsitePayload(
            message=message,
            external_submission_id=external_id,
            name=request.name or fixture["payload"].get("name"),
            email=request.email,
            phone=request.phone,
            company=request.company,
            location=request.location,
        )
    return source, InstagramPayload(
        message=message,
        external_event_id=external_id,
        sender_id=request.sender_id or f"browser-{uuid4().hex[:12]}",
        instagram_username=request.username or fixture["payload"].get("instagram_username"),
        sender_name=request.name,
    )


def _json_action(row: OutboundAction) -> dict[str, Any]:
    try:
        message = json.loads(row.message) if row.message else None
    except json.JSONDecodeError:
        message = row.message
    return {
        "id": row.id,
        "lead_id": row.lead_id,
        "type": row.action_type,
        "status": row.status,
        "attempt_count": row.attempt_count,
        "idempotency_key": row.idempotency_key,
        "message": _redact_demo_action(message),
        "external_reference": row.external_reference,
        "error": redact(row.error),
        "created_at": row.created_at.isoformat(),
    }


_ISO_SLOT = re.compile(r"\b\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\+\d{2}:\d{2}|Z)(?=$|[^0-9])")


def _redact_demo_action(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: (item if key in {"slot", "offered_slots"} else _redact_demo_action(item))
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_redact_demo_action(item) for item in value]
    if isinstance(value, str):
        slots: list[str] = []

        def replace_slot(match):
            slots.append(match.group(0))
            return f"__DEMO_SLOT_{len(slots) - 1}__"

        safe = _ISO_SLOT.sub(replace_slot, value)
        safe = redact(safe)
        for index, slot in enumerate(slots):
            safe = safe.replace(f"__DEMO_SLOT_{index}__", slot)
        return safe
    return value


def _lead_data(session: Session, row: LeadRecord) -> dict[str, Any]:
    actions = session.scalars(
        select(OutboundAction)
        .where(OutboundAction.lead_id == row.id)
        .order_by(OutboundAction.created_at)
    ).all()
    activities = session.scalars(
        select(ActivityRecord)
        .where(ActivityRecord.lead_id == row.id)
        .order_by(ActivityRecord.created_at)
    ).all()
    audits = session.scalars(
        select(AuditLog).where(AuditLog.lead_id == row.id).order_by(AuditLog.created_at)
    ).all()
    errors = session.scalars(
        select(ErrorQueueRecord)
        .where(ErrorQueueRecord.lead_id == row.id)
        .order_by(ErrorQueueRecord.created_at)
    ).all()
    qualification = row.qualification or {}
    score_signals = row.score_signals or []
    offered_slots = []
    for action in actions:
        try:
            offered_slots.extend(json.loads(action.message or "{}").get("offered_slots", []))
        except (json.JSONDecodeError, AttributeError):
            continue
    events = session.scalars(
        select(WebhookEvent)
        .where(WebhookEvent.lead_id == row.id)
        .order_by(WebhookEvent.received_at)
    ).all()
    return {
        "id": row.id,
        "source": row.source,
        "name": row.name,
        "email": redact(row.email),
        "phone": redact(row.phone),
        "instagram_handle": redact(row.instagram_handle),
        "message": redact(row.message),
        "classification": row.classification,
        "numeric_score": row.numeric_score,
        "confidence": row.confidence,
        "reason": row.score_reason,
        "signals": score_signals,
        "rubric_version": row.rubric_version,
        "status": row.status,
        "opted_out": row.opted_out,
        "qualification": qualification,
        "created_at": row.created_at.isoformat(),
        "updated_at": row.updated_at.isoformat(),
        "activities": [
            {
                "id": item.id,
                "type": item.activity_type,
                "description": redact(item.description),
                "metadata": redact(item.metadata_json or {}),
                "created_at": item.created_at.isoformat(),
            }
            for item in activities
        ],
        "actions": [_json_action(item) for item in actions],
        "audits": [
            {
                "id": item.id,
                "operation": item.operation,
                "decision": redact(item.decision),
                "action": redact(item.action),
                "model": item.model_identifier,
                "prompt_version": item.prompt_version,
                "metadata": redact(item.metadata_json or {}),
                "created_at": item.created_at.isoformat(),
            }
            for item in audits
        ],
        "errors": [
            {
                "id": item.id,
                "action_id": item.action_id,
                "category": item.error_code,
                "description": redact(item.description),
                "status": item.failure_status,
                "retry_count": item.attempt_count,
                "max_attempts": item.max_attempts,
                "retry_eligible_at": item.retry_eligible_at.isoformat()
                if item.retry_eligible_at
                else None,
                "metadata": redact(item.recovery_metadata or {}),
            }
            for item in errors
        ],
        "events": [
            {
                "id": item.id,
                "source": item.source,
                "status": item.processing_status,
                "received_at": item.received_at.isoformat(),
            }
            for item in events
        ],
        "offered_slots": list(dict.fromkeys(offered_slots)),
    }


@router.get("/demo", include_in_schema=False)
def demo_page():
    availability = live_availability()
    live_option = '<option value="live" disabled>Live AI Qualification (Gemini)</option>'
    if availability["enabled"]:
        live_option = '<option value="live">Live AI Qualification (Gemini)</option>'
    template = UI_PATH.read_text(encoding="utf-8")
    page = template.replace(
        '<option value="live" disabled>Live AI Qualification (Gemini)</option>', live_option
    )
    return HTMLResponse(page, headers={"Cache-Control": "no-store"})


@router.get("/demo/inquiry.js", include_in_schema=False)
def inquiry_script():
    return FileResponse(INQUIRY_JS_PATH, media_type="text/javascript")


@router.get("/api/demo/summary")
def demo_summary(session: Session = Depends(get_demo_session)):
    leads = session.scalars(select(LeadRecord)).all()
    actions = session.scalars(select(OutboundAction)).all()
    activities = session.scalars(
        select(ActivityRecord).order_by(desc(ActivityRecord.created_at)).limit(12)
    ).all()
    review_count = sum(1 for lead in leads if lead.status == "HANDED_OVER")
    bookings = [
        action
        for action in actions
        if action.action_type == "CALENDAR_BOOKING" and action.status == "SUCCESS"
    ]
    failed_actions = sum(1 for action in actions if action.status == "FAILED")
    by_class = {
        label: sum(1 for lead in leads if lead.classification == label)
        for label in ("HOT", "WARM", "COLD")
    }
    return {
        "mode": "OFFLINE DEMO / SIMULATED ACTIONS",
        "provider": "FakeLLMClient (synthetic fixture responses)",
        "total_leads": len(leads),
        "classification": by_class,
        "booked_consultations": len(bookings),
        "human_review": review_count,
        "opted_out": sum(1 for lead in leads if lead.opted_out or lead.status == "OPTED_OUT"),
        "failed_actions": failed_actions,
        "recent_activity": [
            {
                "lead_id": row.lead_id,
                "type": row.activity_type,
                "description": redact(row.description),
                "created_at": row.created_at.isoformat(),
            }
            for row in activities
        ],
        "recent_actions": [
            _json_action(action)
            for action in sorted(actions, key=lambda item: item.created_at, reverse=True)[:8]
        ],
        "recent_bookings": [
            _json_action(action)
            for action in sorted(bookings, key=lambda item: item.created_at, reverse=True)[:5]
        ],
    }


@router.get("/api/demo/leads")
def demo_leads(
    source: str | None = None,
    classification: str | None = None,
    status: str | None = None,
    human_review: bool | None = None,
    session: Session = Depends(get_demo_session),
):
    query = select(LeadRecord).order_by(desc(LeadRecord.created_at))
    if source:
        query = query.where(LeadRecord.source == source)
    if classification:
        query = query.where(LeadRecord.classification == classification)
    if status:
        query = query.where(LeadRecord.status == status)
    rows = session.scalars(query).all()
    if human_review is not None:
        rows = [row for row in rows if (row.status == "HANDED_OVER") is human_review]
    return [_lead_data(session, row) for row in rows]


@router.get("/api/demo/leads/{lead_id}")
def demo_lead(lead_id: UUID, session: Session = Depends(get_demo_session)):
    row = session.get(LeadRecord, str(lead_id))
    if row is None:
        raise HTTPException(404, "Demo lead not found")
    return _lead_data(session, row)


@router.get("/api/demo/providers")
def inquiry_providers():
    return {"offline": "Deterministic local extraction", "live": live_availability()}


@router.post("/api/demo/inquiries", status_code=202)
def capture_inquiry(request: InquiryRequest, session: Session = Depends(get_demo_session)):
    external_id = request.external_event_id or f"browser-{uuid4().hex}"
    try:
        if request.source == "WEBSITE":
            payload = WebsitePayload(
                message=request.message,
                name=request.name,
                email=request.email,
                phone=request.phone,
                company=request.company,
                location=request.location,
                external_submission_id=external_id,
            )
        else:
            payload = InstagramPayload(
                message=request.message,
                sender_id=request.sender_id or f"browser-{uuid4().hex}",
                instagram_username=request.username,
                sender_name=request.name,
                email=request.email,
                phone=request.phone,
                company=request.company,
                location=request.location,
                external_event_id=external_id,
            )
    except ValidationError as exc:
        raise HTTPException(422, "Enter a nonempty inquiry using the supported fields") from exc
    try:
        capture = CaptureService(WebhookEventRepository(session))
        receipt = (
            capture.capture_website(payload)
            if request.source == "WEBSITE"
            else capture.capture_instagram(payload)
        )
        session.commit()
        resolution = IdentityResolutionService(session).resolve_event(UUID(receipt.event_id))
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(409, "This source event ID was already captured") from exc
    except SQLAlchemyError as exc:
        session.rollback()
        raise HTTPException(503, "The inquiry could not be saved") from exc
    return {
        "event_id": receipt.event_id,
        "lead_id": str(resolution.lead_id) if resolution.lead_id else None,
        "source": receipt.source,
        "resolution": resolution.outcome.value,
    }


def _check_inquiry_mode(mode: str, confirm_live: bool) -> None:
    if mode == "live":
        if not confirm_live:
            raise HTTPException(400, "Confirm the live request before processing")
        if not live_availability()["enabled"]:
            raise HTTPException(503, "Live Gemini qualification is not configured or has no budget")


@router.post("/api/demo/qualify", status_code=201)
def qualify_inquiry(
    request: InquiryProcessingRequest, session: Session = Depends(get_demo_session)
):
    from sqlalchemy.orm import sessionmaker

    _check_inquiry_mode(request.mode, request.confirm_live)
    event = session.get(WebhookEvent, str(request.event_id))
    if event is None or event.lead_id is None:
        raise HTTPException(404, "Captured inquiry or resolved lead not found")
    factory = sessionmaker(bind=session.get_bind(), expire_on_commit=False)
    extraction = inquiry_extraction(request.mode, str(event.id), event.payload_json or {})
    actions = ActionOrchestrationService(factory)
    service = LeadAutomationWorkflowService(
        factory, QualificationWorkflowService(factory, extraction), action_service=actions
    )
    result = service.process_event(request.event_id)
    session.expire_all()
    row = session.get(LeadRecord, str(result.lead_id)) if result.lead_id else None
    failure = session.scalar(
        select(ErrorQueueRecord)
        .where(
            ErrorQueueRecord.event_id == str(request.event_id),
            ErrorQueueRecord.operation_type.in_(
                ["QUALIFICATION_EXTRACTION", "QUALIFICATION_RETRY"]
            ),
        )
        .order_by(desc(ErrorQueueRecord.created_at))
        .limit(1)
    )
    metadata = (failure.recovery_metadata or {}) if failure else {}
    return {
        "event_id": str(request.event_id),
        "lead_id": str(result.lead_id) if result.lead_id else None,
        "provider": "Gemini" if request.mode == "live" else "Offline deterministic extraction",
        "qualification_outcome": result.qualification_outcome,
        "route": result.routing_decision.route.value if result.routing_decision else None,
        "requires_human_review": result.requires_human_review,
        "failure": (
            {
                "category": metadata.get("failure_category") or failure.error_code,
                "http_status": metadata.get("http_status"),
                "retry_eligible_at": (
                    failure.retry_eligible_at.isoformat() if failure.retry_eligible_at else None
                ),
            }
            if failure
            else None
        ),
        "lead": _lead_data(session, row) if row else None,
    }


@router.post("/api/demo/clarify", status_code=201)
def clarify_inquiry(request: InquiryReplyRequest, session: Session = Depends(get_demo_session)):
    _check_inquiry_mode(request.mode, request.confirm_live)
    original = session.scalar(
        select(WebhookEvent)
        .where(WebhookEvent.lead_id == str(request.lead_id))
        .order_by(desc(WebhookEvent.received_at))
        .limit(1)
    )
    if original is None:
        raise HTTPException(404, "Original inquiry not found")
    data = dict(original.payload_json or {})
    data.update(message=request.message, timestamp=None)
    try:
        capture = CaptureService(WebhookEventRepository(session))
        if original.source == "WEBSITE":
            data["external_submission_id"] = f"browser-{uuid4().hex}"
            receipt = capture.capture_website(WebsitePayload.model_validate(data))
        else:
            data["external_event_id"] = f"browser-{uuid4().hex}"
            receipt = capture.capture_instagram(InstagramPayload.model_validate(data))
        event = session.get(WebhookEvent, receipt.event_id)
        event.lead_id = str(request.lead_id)
        session.commit()
    except (ValidationError, SQLAlchemyError) as exc:
        session.rollback()
        raise HTTPException(503, "The clarification could not be saved") from exc
    return qualify_inquiry(
        InquiryProcessingRequest(
            event_id=UUID(receipt.event_id), mode=request.mode, confirm_live=request.confirm_live
        ),
        session,
    )


@router.post("/api/demo/process", status_code=201)
def process_demo_lead(request: DemoProcessRequest, session: Session = Depends(get_demo_session)):
    scenario = request.scenario
    fixture = _scenario_fixture(scenario)
    if request.event_id:
        event = session.get(WebhookEvent, str(request.event_id))
        if event is None or event.lead_id is None:
            raise HTTPException(404, "Captured demo event was not found")
        lead_id = UUID(event.lead_id)
        event_id = UUID(event.id)
        receipt_status = event.processing_status
    else:
        source, payload = _make_capture_payload(request, fixture, scenario)
        try:
            capture = CaptureService(WebhookEventRepository(session))
            receipt = (
                capture.capture_website(payload)
                if source == "WEBSITE"
                else capture.capture_instagram(payload)
            )
            session.commit()
            resolution = IdentityResolutionService(session).resolve_event(UUID(receipt.event_id))
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            raise HTTPException(409, "This source event ID was already captured") from exc
        except SQLAlchemyError as exc:
            session.rollback()
            raise HTTPException(503, "Isolated demo database could not save the inquiry") from exc
        if resolution.lead_id is None:
            raise HTTPException(409, "Identity conflict requires human review")
        lead_id = resolution.lead_id
        event_id = UUID(receipt.event_id)
        receipt_status = receipt.status
    session_factory = session.get_bind()
    from sqlalchemy.orm import sessionmaker

    factory = sessionmaker(bind=session_factory, expire_on_commit=False)
    service, _actions = _workflow(
        factory,
        fixture.get("qualification", {}),
        fail_first_message=scenario == "recovery",
    )
    result = service.process_event(event_id)
    row = session.get(LeadRecord, str(result.lead_id or lead_id))
    if row:
        session.refresh(row)
    return {
        "event_id": str(event_id),
        "lead_id": str(result.lead_id or lead_id),
        "scenario": scenario,
        "provider": "FakeLLMClient (synthetic fixture; no live request)",
        "qualification_outcome": result.qualification_outcome,
        "route": result.routing_decision.route.value if result.routing_decision else None,
        "requires_human_review": result.requires_human_review,
        "capture_status": receipt_status,
        "lead": _lead_data(session, row) if row else None,
    }


@router.post("/api/demo/capture", status_code=202)
def capture_demo_lead(request: DemoProcessRequest, session: Session = Depends(get_demo_session)):
    fixture = _scenario_fixture(request.scenario)
    try:
        source, payload = _make_capture_payload(request, fixture, request.scenario)
    except ValidationError as exc:
        raise HTTPException(422, "Inquiry did not match the supported capture schema") from exc
    try:
        capture = CaptureService(WebhookEventRepository(session))
        receipt = (
            capture.capture_website(payload)
            if source == "WEBSITE"
            else capture.capture_instagram(payload)
        )
        session.commit()
        resolution = IdentityResolutionService(session).resolve_event(UUID(receipt.event_id))
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(409, "This source event ID was already captured") from exc
    except SQLAlchemyError as exc:
        session.rollback()
        raise HTTPException(503, "Isolated demo database could not save the inquiry") from exc
    return {
        "event_id": receipt.event_id,
        "lead_id": str(resolution.lead_id) if resolution.lead_id else None,
        "source": receipt.source,
        "capture_status": receipt.status,
        "resolution": resolution.outcome.value,
        "message": redact(payload.message),
        "workflow_started": False,
    }


@router.post("/api/demo/book")
def book_demo_slot(request: BookingRequest, session: Session = Depends(get_demo_session)):
    from sqlalchemy.orm import sessionmaker

    factory = sessionmaker(bind=session.get_bind(), expire_on_commit=False)
    service, _ = _workflow(factory, {})
    try:
        result = service.handle_slot_selection(request.lead_id, request.slot)
        row = session.get(LeadRecord, str(request.lead_id))
        return {
            "outcome": result.outcome,
            "booking": result.booking.__dict__ if result.booking else None,
            "confirmation": result.confirmation.__dict__ if result.confirmation else None,
            "lead": _lead_data(session, row) if row else None,
            "simulated": True,
        }
    except OperationalError as exc:
        raise HTTPException(
            status_code=503,
            detail=(
                "Booking could not be confirmed because the database is temporarily busy. "
                "Check the current booking status before retrying."
            ),
        ) from exc


@router.post("/api/demo/reply")
def reply_to_clarification(request: ReplyRequest, session: Session = Depends(get_demo_session)):
    lead = session.get(LeadRecord, str(request.lead_id))
    if lead is None:
        raise HTTPException(404, "Demo lead not found")
    return process_demo_lead(
        DemoProcessRequest(
            scenario="clarification_reply",
            name=lead.name,
            email=lead.email,
            phone=lead.phone,
            message=request.message,
        ),
        session,
    )


@router.post("/api/demo/leads/{lead_id}/replay")
def replay_demo_event(
    lead_id: UUID, event_id: UUID = Query(...), session: Session = Depends(get_demo_session)
):
    from sqlalchemy.orm import sessionmaker

    factory = sessionmaker(bind=session.get_bind(), expire_on_commit=False)
    event = session.get(WebhookEvent, str(event_id))
    if event is None or event.lead_id != str(lead_id):
        raise HTTPException(404, "Event does not belong to this demo lead")
    service, _ = _workflow(factory, {})
    result = service.process_event(event_id)
    row = session.get(LeadRecord, str(lead_id))
    return {
        "qualification_outcome": result.qualification_outcome,
        "duplicate": result.qualification_outcome == "DUPLICATE_EVENT",
        "lead": _lead_data(session, row),
    }


@router.post("/api/demo/errors/{action_id}/retry")
def retry_demo_action(action_id: UUID, session: Session = Depends(get_demo_session)):
    from sqlalchemy.orm import sessionmaker

    factory = sessionmaker(bind=session.get_bind(), expire_on_commit=False)
    actions = ActionOrchestrationService(factory)
    result = actions.retry_action(action_id)
    return {"outcome": result.outcome, "action": result.action.__dict__ if result.action else None}


@router.get("/api/demo/reviews")
def demo_reviews(session: Session = Depends(get_demo_session)):
    rows = session.scalars(
        select(LeadRecord)
        .where(LeadRecord.status == "HANDED_OVER")
        .order_by(desc(LeadRecord.updated_at))
    ).all()
    return [_lead_data(session, row) for row in rows]


@router.get("/api/demo/errors")
def demo_errors(session: Session = Depends(get_demo_session)):
    rows = session.scalars(
        select(ErrorQueueRecord).order_by(desc(ErrorQueueRecord.created_at))
    ).all()
    return [
        {
            "id": row.id,
            "lead_id": row.lead_id,
            "event_id": row.event_id,
            "action_id": row.action_id,
            "operation": row.operation_type,
            "category": row.error_code,
            "description": redact(row.description),
            "attempt_count": row.attempt_count,
            "max_attempts": row.max_attempts,
            "retry_eligible_at": row.retry_eligible_at.isoformat()
            if row.retry_eligible_at
            else None,
            "status": row.failure_status,
            "metadata": redact(row.recovery_metadata or {}),
        }
        for row in rows
    ]


@router.get("/api/demo/audit")
def demo_audit(session: Session = Depends(get_demo_session)):
    rows = session.scalars(select(AuditLog).order_by(desc(AuditLog.created_at)).limit(150)).all()
    return [
        {
            "id": row.id,
            "lead_id": row.lead_id,
            "operation": row.operation,
            "decision": redact(row.decision),
            "action": redact(row.action),
            "model": row.model_identifier,
            "prompt_version": row.prompt_version,
            "input": redact(row.masked_input),
            "output": redact(row.sanitized_model_output),
            "metadata": redact(row.metadata_json),
            "created_at": row.created_at.isoformat(),
        }
        for row in rows
    ]


@router.get("/api/demo/evaluation")
def demo_evaluation():
    root = PROJECT_ROOT / "evaluation" / "results"
    live = root / "continuation_dec18_live"
    fake = root / "continuation_dec18_fake"

    def read_json(path: Path):
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None

    def read_jsonl(path: Path):
        if not path.exists():
            return []
        return [
            json.loads(line)
            for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]

    live_status = read_json(live / "run_manifest.json") or {}
    live_v1 = read_json(live / "v1_metrics.json") or {}
    live_v2 = read_json(live / "v2_metrics.json") or {}
    paired = read_json(live / "paired_case_comparison.json") or {}
    fake_status = read_json(fake / "run_manifest.json") or {}
    fake_v1 = read_json(fake / "v1_metrics.json") or {}
    fake_v2 = read_json(fake / "v2_metrics.json") or {}
    ledger = read_json(root / "request_ledger.json") or {}
    dedup_audit = (
        read_json(root / "continuation_dec18_offline" / "offline_dedup_audit_manifest.json") or {}
    )
    optout_audit = (
        read_json(
            root / "continuation_dec18_offline" / "optout_policy_1021fe457824_offline_manifest.json"
        )
        or {}
    )
    optout_rows = read_jsonl(
        root / "continuation_dec18_offline" / "optout_policy_1021fe457824_offline.jsonl"
    )
    dedup_rows = read_jsonl(root / "continuation_dec18_offline" / "offline_dedup_audit.jsonl")
    dataset_path = PROJECT_ROOT / "evaluation" / "datasets" / "lead_cases_v1.jsonl"
    dataset_cases = sum(1 for line in dataset_path.open(encoding="utf-8") if line.strip())
    live_variants = live_status.get("variants", {})
    fake_variants = fake_status.get("variants", {})
    paired_variants = paired.get("variants", {})

    def paired_accuracy(variant: str):
        metric = paired_variants.get(variant, {}).get("classification", {})
        return {
            "correct": metric.get("correct_predictions", 0),
            "total": metric.get("applicable_cases", 0),
            "accuracy": metric.get("accuracy"),
            "hot_recall": metric.get("per_class", {}).get("HOT", {}).get("recall"),
        }

    def additional_metrics(variant: str):
        metrics = paired_variants.get(variant, {})
        extraction = metrics.get("extraction", {})
        workflow = metrics.get("workflow", {})
        performance = metrics.get("performance", {})
        return {
            "critical_field_accuracy": extraction.get("critical_field_accuracy"),
            "critical_field_correct": extraction.get("critical_field_correct"),
            "critical_field_denominator": extraction.get("critical_field_denominator"),
            "routing": workflow.get("routing", {}),
            "confusion_matrix": metrics.get("classification", {}).get("confusion_matrix", {}),
            "latency_ms": performance.get("latency_ms", {}),
            "input_tokens": performance.get("input_tokens", {}),
            "output_tokens": performance.get("output_tokens", {}),
        }

    summary = {
        "dataset_cases": dataset_cases,
        "live_completed": sum(v.get("completed_cases", 0) for v in live_variants.values()),
        "paired_cases": paired.get("paired_sample_size", 0),
        "offline_completed": sum(v.get("completed_cases", 0) for v in fake_variants.values()),
        "ledger_used": ledger.get(
            "requests_used", live_status.get("requests_used_including_preflight")
        ),
        "ledger_maximum": ledger.get("maximum", live_status.get("request_budget")),
        "ledger_remaining": max(0, ledger.get("maximum", 0) - ledger.get("requests_used", 0)),
        "paired_v1": paired_accuracy("v1"),
        "paired_v2": paired_accuracy("v2"),
        "paired_details_v1": additional_metrics("v1"),
        "paired_details_v2": additional_metrics("v2"),
        "dedup_audit_passed": dedup_audit.get("scenario_passed"),
        "dedup_audit_total": dedup_audit.get("scenario_count"),
        "dedup_audit_pass_verdicts": sum(
            row.get("evaluation_verdict") == "PASS" for row in dedup_rows
        ),
        "optout_audit_rows": optout_audit.get("paired_rows"),
        "optout_enforced": sum(
            bool(row.get("actual", {}).get("opt_out_enforced")) for row in optout_rows
        ),
        "optout_enforced_total": len(optout_rows),
        "optout_composite_pass": sum(
            row.get("evaluation_verdict") == "PASS" for row in optout_rows
        ),
        "optout_composite_fail": sum(
            row.get("evaluation_verdict") == "FAIL" for row in optout_rows
        ),
        "optout_audit_calls": optout_audit.get("provider_calls"),
        "optout_audit_extraction_calls": optout_audit.get("llm_extraction_calls"),
        "live_status": live_status.get("run_status"),
        "live_stop_reason": live_status.get("stop_reason"),
        "provider": live_status.get("model"),
    }
    return {
        "summary": summary,
        "live_status": live_status,
        "live_v1": live_v1,
        "live_v2": live_v2,
        "paired": paired,
        "fake_status": fake_status,
        "fake_v1": fake_v1,
        "fake_v2": fake_v2,
        "ledger": ledger,
        "limitations": (
            "Corrected live comparison is partial and stopped on HTTP 429. Fake-provider results "
            "are execution-path checks, not live Gemini quality metrics."
        ),
    }
