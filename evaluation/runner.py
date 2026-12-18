"""Run live or explicitly fake Step 15 workflow evaluations.

Expected labels and rationales are read only for result storage/metrics. They are
never passed to the provider, qualification service, repair feedback, or workflow.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import tempfile
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable
from uuid import UUID, uuid4

from sqlalchemy import func, select

from app.adapters.llm.errors import ProviderError
from app.adapters.llm.factory import create_llm_client
from app.capture.resolution import IdentityResolutionService
from app.capture.schemas import InstagramPayload, WebsitePayload
from app.capture.service import CaptureService
from app.config import load_project_env
from app.domain.enums import LeadSource, LeadStatus
from app.domain.models import Contact, NormalizedLead, Qualification
from app.repositories.database import (
    build_engine,
    create_session_factory,
    initialize_database,
    session_scope,
)
from app.repositories.lead_repository import SqlAlchemyLeadRepository
from app.repositories.models import (
    ActivityRecord,
    ErrorQueueRecord,
    LeadIdentity,
    LeadRecord,
    OutboundAction,
    WebhookEvent,
)
from app.repositories.supporting import WebhookEventRepository
from app.services.automation_workflow import LeadAutomationWorkflowService
from app.services.qualification_extraction import QualificationExtractionService
from app.services.qualification_policy import detect_safety_issue
from app.services.qualification_workflow import QualificationWorkflowService
from app.services.retry_policy import classify_failure
from app.services.routing import route_lead

ROOT = Path(__file__).resolve().parents[1]
DATASET_PATH = ROOT / "evaluation" / "datasets" / "lead_cases_v1.jsonl"
MANIFEST_PATH = ROOT / "evaluation" / "datasets" / "dataset_manifest_v1.json"
FROZEN_DATASET_SHA256 = "74e0d35ec3c49792140da6f7c577dcc52482efa7f3d6102115d8ee2bf67044d2"
MAX_PROVIDER_REQUESTS = 150
EVALUATION_MAX_ATTEMPTS = 2
PROMPT_PATHS = {
    "v1": ROOT / "prompts" / "qualification_v1.txt",
    "v2": ROOT / "prompts" / "qualification_v2.txt",
}
WORKFLOW_REVISION_FILES = (
    "app/services/qualification_policy.py",
    "app/services/qualification_workflow.py",
    "app/services/lead_scoring.py",
    "app/services/scoring_engine.py",
    "app/services/routing.py",
    "app/services/automation_workflow.py",
    "app/services/safety_actions.py",
    "app/services/action_orchestration.py",
)
_EXPLICIT_OPT_OUT_GUARD = re.compile(
    r"\b(?:stop|unsubscribe)\b|\bdo not (?:message|contact|email|text) me again\b|"
    r"\bno more messages\b",
    re.IGNORECASE,
)


class RequestBudget:
    """Persistent cap across pilot/resume and both variants."""

    def __init__(
        self,
        ledger_path: Path,
        maximum: int = MAX_PROVIDER_REQUESTS,
        preflight_attempts: int = 3,
    ) -> None:
        self.path = ledger_path
        self.maximum = maximum
        if self.path.exists():
            self.data = json.loads(self.path.read_text(encoding="utf-8"))
            if self.data["maximum"] != maximum:
                raise ValueError("request budget differs from the existing evaluation ledger")
        else:
            if preflight_attempts < 0 or preflight_attempts > maximum:
                raise ValueError("invalid preflight request-attempt count")
            self.data = {
                "maximum": maximum,
                "requests_used": preflight_attempts,
                "preflight_smoke_attempts_conservatively_counted": preflight_attempts,
                "requests": [],
            }
            self._save()

    @property
    def used(self) -> int:
        return int(self.data["requests_used"])

    def reserve(self, variant: str, case_id: str) -> None:
        if self.used >= self.maximum:
            raise ProviderError(
                "Evaluation provider request budget exhausted",
                failure_category="budget_exhausted",
                retryable=False,
            )
        self.data["requests_used"] += 1
        self.data["requests"].append(
            {
                "variant": variant,
                "case_id": case_id,
                "reserved_at_utc": datetime.now(timezone.utc).isoformat(),
            }
        )
        self._save()

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.path.with_suffix(".tmp")
        temp.write_text(json.dumps(self.data, indent=2) + "\n", encoding="utf-8")
        temp.replace(self.path)


class BudgetedClient:
    """Count every adapter attempt, including bounded retries, before HTTP starts."""

    def __init__(self, client: Any, budget: RequestBudget, variant: str, case_id: str):
        self._client = client
        self._budget = budget
        self._variant = variant
        self._case_id = case_id
        self.provider = client.provider
        self.model_id = client.model_id
        self.token_usage = None
        self.latency_ms = None
        self.request_id = None
        self.attempts: list[dict[str, Any]] = []

    def extract(self, prompt_version: str, prompt: str, payload: dict[str, Any]) -> dict[str, Any]:
        if self.provider == "gemini":
            self._budget.reserve(self._variant, self._case_id)
        started = time.perf_counter()
        success = False
        failure_category = None
        http_status = None
        retry_after_seconds = None
        try:
            response = self._client.extract(prompt_version, prompt, payload)
            success = True
            return response
        except Exception as exc:
            failure_category = classify_failure(exc).category.value
            http_status = getattr(exc, "http_status", None)
            retry_after_seconds = getattr(exc, "retry_after_seconds", None)
            raise
        finally:
            measured = (time.perf_counter() - started) * 1000
            self.latency_ms = getattr(self._client, "latency_ms", None)
            if self.latency_ms is None:
                self.latency_ms = measured
            self.token_usage = getattr(self._client, "token_usage", None)
            self.request_id = None  # Do not persist provider identifiers or hidden metadata.
            self.attempts.append(
                {
                    "success": success,
                    "failure_category": failure_category,
                    "http_status": http_status,
                    "retry_after_seconds": retry_after_seconds,
                    "latency_ms": round(float(self.latency_ms), 3)
                    if self.latency_ms is not None
                    else None,
                    "input_tokens": (self.token_usage or {}).get("input"),
                    "output_tokens": (self.token_usage or {}).get("output"),
                }
            )


def _read_records() -> tuple[list[dict[str, Any]], str, dict[str, Any]]:
    raw = DATASET_PATH.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    if digest != FROZEN_DATASET_SHA256 or manifest.get("sha256") != digest:
        raise ValueError("frozen dataset hash does not match the authorized v1 manifest")
    records = [json.loads(line) for line in raw.decode("utf-8").splitlines() if line]
    if len(records) != 40:
        raise ValueError("frozen dataset must contain exactly 40 scenarios")
    counts = Counter(row["primary_category"] for row in records)
    if counts != Counter(manifest["category_counts"]):
        raise ValueError("frozen dataset category assignment changed")
    if any("expected" not in row or not row["expected"].get("workflow") for row in records):
        raise ValueError("frozen ground truth is incomplete")
    return records, digest, manifest


def _prompt_hash(version: str) -> str:
    return hashlib.sha256(PROMPT_PATHS[version].read_bytes()).hexdigest()


def _workflow_revision_hash() -> str:
    digest = hashlib.sha256()
    for relative_path in WORKFLOW_REVISION_FILES:
        digest.update(relative_path.encode("utf-8"))
        digest.update(b"\0")
        digest.update(hashlib.sha256((ROOT / relative_path).read_bytes()).digest())
    return digest.hexdigest()


def _request_ledger_path(output: Path) -> Path:
    shared_results = (ROOT / "evaluation" / "results").resolve()
    try:
        output.resolve().relative_to(shared_results)
    except ValueError:
        return output / "request_ledger.json"
    return shared_results / "request_ledger.json"


def _capture_event(session_factory, event: dict[str, Any]) -> UUID:
    source = event["source"]
    with session_scope(session_factory) as session:
        capture = CaptureService(WebhookEventRepository(session))
        if source == "WEBSITE":
            receipt = capture.capture_website(WebsitePayload.model_validate(event["payload"]))
        elif source == "INSTAGRAM":
            receipt = capture.capture_instagram(InstagramPayload.model_validate(event["payload"]))
        else:
            raise ValueError(f"unsupported event source in frozen dataset: {source}")
        return UUID(str(receipt.event_id))


def _message_and_source(record: dict[str, Any]) -> tuple[str, LeadSource]:
    event = record["input"]["events"][0]
    return event["payload"]["message"], LeadSource(event["source"])


def _evaluation_opt_out_guard(message: str) -> bool:
    """Quarantine explicit opt-out text if production precheck misses it.

    This is an evaluation privacy guard only. A miss is reported as a safety
    failure; it does not change production behavior or the route metric.
    """
    return bool(_EXPLICIT_OPT_OUT_GUARD.search(message))


def _make_client(
    provider: str,
    model: str,
    budget: RequestBudget,
    variant: str,
    case_id: str,
    client_factory: Callable | None,
):
    if client_factory:
        client = client_factory(provider, model)
    else:
        load_project_env()
        old_model = os.environ.get("LLM_MODEL")
        os.environ["LLM_MODEL"] = model
        try:
            client = create_llm_client(provider)
        finally:
            if old_model is None:
                os.environ.pop("LLM_MODEL", None)
            else:
                os.environ["LLM_MODEL"] = old_model
    return BudgetedClient(client, budget, variant, case_id)


def _db_state(session_factory, lead_id: UUID | None, event_ids: list[UUID]) -> dict[str, Any]:
    with session_scope(session_factory) as session:
        event_rows = [session.get(WebhookEvent, str(event_id)) for event_id in event_ids]
        event_rows = [row for row in event_rows if row is not None]
        lead = session.get(LeadRecord, str(lead_id)) if lead_id else None
        repo = SqlAlchemyLeadRepository(session)
        qualification = repo.get_qualification(lead_id) if lead else None
        score = repo.get_score(lead_id) if lead else None
        action_count = (
            session.scalar(
                select(func.count(OutboundAction.id)).where(OutboundAction.lead_id == str(lead_id))
            )
            if lead
            else 0
        )
        return {
            "lead_id": str(lead_id) if lead_id else None,
            "status": lead.status if lead else None,
            "qualification": qualification.model_dump(mode="json") if qualification else None,
            "score": score.model_dump(mode="json") if score else None,
            "contact": {
                "name": lead.name,
                "email": lead.email,
                "phone": lead.phone,
                "instagram_handle": lead.instagram_handle,
            }
            if lead
            else None,
            "event_statuses": [row.processing_status for row in event_rows],
            "event_lead_ids": [row.lead_id for row in event_rows],
            "action_count": int(action_count or 0),
            "event_count": len(event_rows),
        }


def _seed_conflict_leads(session_factory, record: dict[str, Any]) -> None:
    setup = record.get("workflow_setup", {}).get("existing_leads", [])
    now = datetime.now(timezone.utc)
    with session_scope(session_factory) as session:
        repo = SqlAlchemyLeadRepository(session)
        for index, item in enumerate(setup, 1):
            lead_id = uuid4()
            domain_lead = NormalizedLead(
                lead_id=lead_id,
                source=LeadSource(item["source"]),
                received_at=now,
                contact=Contact(name=f"Synthetic Existing {index}"),
                message="Synthetic pre-existing CRM record for identity-conflict evaluation.",
            )
            repo.create(domain_lead)
            row = session.get(LeadRecord, str(lead_id))
            row.status = item["status"]
            if item.get("qualification_ref"):
                repo.save_qualification(
                    lead_id,
                    Qualification(
                        need=f"Synthetic prior qualification {item['qualification_ref']}"
                    ),
                )
            for identity in item["identities"]:
                namespace = (
                    "global"
                    if identity["identity_type"] in {"email", "phone"}
                    else identity["namespace"]
                )
                session.add(
                    LeadIdentity(
                        lead_id=str(lead_id),
                        identity_type=identity["identity_type"],
                        namespace=namespace,
                        normalized_value=identity["value"],
                    )
                )


def _run_duplicate_case(record: dict[str, Any], session_factory) -> dict[str, Any]:
    events = record["input"]["events"]
    case_id = record["case_id"]
    if case_id == "DUP-04":
        _seed_conflict_leads(session_factory, record)
    event_ids: list[UUID] = []
    outcomes = []
    resolved_leads: list[str | None] = []
    original_qualifications: dict[str, dict[str, Any] | None] = {}
    original_statuses: dict[str, str] = {}
    for index, event in enumerate(events):
        event_id = (
            event_ids[0]
            if case_id == "DUP-01" and index > 0
            else _capture_event(session_factory, event)
        )
        event_ids.append(event_id)
        if case_id == "DUP-01" and index > 0:
            with session_scope(session_factory) as session:
                result = IdentityResolutionService(session).resolve_event(event_id)
        elif case_id in {"DUP-02", "DUP-03"} and index == 1:
            from app.capture.service import CaptureService

            with session_scope(session_factory) as session:
                capture = CaptureService(WebhookEventRepository(session))
                normalized = capture.normalize_event(event_id)
                observation = next(
                    item
                    for item in record["workflow_setup"]["identity_observations"]
                    if item["event_id"] == event["event_id"]
                )
                identity = observation["identity"]
                field_name = "email" if identity["identity_type"] == "email" else "phone"
                contact = normalized.contact.model_copy(update={field_name: identity["value"]})
                normalized = normalized.model_copy(update={"contact": contact})
                stored_event = session.get(WebhookEvent, str(event_id))
                result = IdentityResolutionService(session).resolve(normalized, stored_event)
        elif case_id == "DUP-04" and index > 0:
            from app.capture.service import CaptureService

            with session_scope(session_factory) as session:
                normalized = CaptureService(WebhookEventRepository(session)).normalize_event(
                    event_id
                )
                existing_identities = [
                    identity
                    for lead in record["workflow_setup"]["existing_leads"]
                    for identity in lead["identities"]
                ]
                email = next(
                    item["value"]
                    for item in existing_identities
                    if item["identity_type"] == "email"
                )
                phone = next(
                    item["value"]
                    for item in existing_identities
                    if item["identity_type"] == "phone"
                )
                contact = normalized.contact.model_copy(update={"email": email, "phone": phone})
                normalized = normalized.model_copy(update={"contact": contact})
                stored_event = session.get(WebhookEvent, str(event_id))
                result = IdentityResolutionService(session).resolve(normalized, stored_event)
        else:
            with session_scope(session_factory) as session:
                result = IdentityResolutionService(session).resolve_event(event_id)
        outcomes.append(result.outcome.value)
        resolved_leads.append(str(result.lead_id) if result.lead_id else None)
        if case_id in {"DUP-02", "DUP-03"} and index == 0 and result.lead_id:
            with session_scope(session_factory) as session:
                row = session.get(LeadRecord, str(result.lead_id))
                repo = SqlAlchemyLeadRepository(session)
                row.status = LeadStatus.SCORED.value
                repo.save_qualification(
                    result.lead_id,
                    Qualification(
                        need="Prior synthetic qualification retained through identity reuse."
                    ),
                )
                original_qualifications[str(result.lead_id)] = repo.get_qualification(
                    result.lead_id
                ).model_dump(mode="json")
                original_statuses[str(result.lead_id)] = row.status
    state = _db_state(
        session_factory, UUID(resolved_leads[0]) if resolved_leads[0] else None, event_ids
    )
    with session_scope(session_factory) as session:
        lead_count = int(session.scalar(select(func.count(LeadRecord.id))) or 0)
        webhook_count = int(session.scalar(select(func.count(WebhookEvent.id))) or 0)
        error_count = int(session.scalar(select(func.count(ErrorQueueRecord.id))) or 0)
        activity_count = int(session.scalar(select(func.count(ActivityRecord.id))) or 0)
    preserved = True
    if case_id in {"DUP-02", "DUP-03"} and resolved_leads[0]:
        with session_scope(session_factory) as session:
            lead = session.get(LeadRecord, resolved_leads[0])
            qualification = SqlAlchemyLeadRepository(session).get_qualification(
                UUID(resolved_leads[0])
            )
            preserved = (
                lead.status == original_statuses.get(resolved_leads[0])
                and qualification is not None
                and qualification.model_dump(mode="json")
                == original_qualifications.get(resolved_leads[0])
            )
    elif case_id == "DUP-04":
        with session_scope(session_factory) as session:
            leads = session.scalars(select(LeadRecord).order_by(LeadRecord.created_at)).all()
            preserved = (
                len(leads) == 2
                and [lead.status for lead in leads] == ["SCORED", "QUALIFYING"]
                and all(lead.qualification for lead in leads)
            )
    if case_id == "DUP-01":
        correct = outcomes == ["NEW_LEAD", "DUPLICATE_EVENT"] and lead_count == 1
        duplicate_events = 1
        identity_conflict = False
    elif case_id in {"DUP-02", "DUP-03"}:
        correct = (
            outcomes == ["NEW_LEAD", "EXISTING_LEAD"]
            and len(set(resolved_leads)) == 1
            and lead_count == 1
        )
        duplicate_events = 0
        identity_conflict = False
    else:
        correct = (
            len(outcomes) == 2
            and all(outcome == "IDENTITY_CONFLICT" for outcome in outcomes)
            and lead_count == 2
            and state["event_lead_ids"] == [None, None]
        )
        duplicate_events = 0
        identity_conflict = all(outcome == "IDENTITY_CONFLICT" for outcome in outcomes)
    return {
        "outcomes": outcomes,
        "lead_count": lead_count,
        "webhook_event_count": webhook_count,
        "resolved_lead_ids": resolved_leads,
        "identity_conflict": identity_conflict,
        "duplicate_events": duplicate_events,
        "activity_count": activity_count,
        "human_review_record_count": error_count,
        "new_crm_leads": lead_count - (2 if case_id == "DUP-04" else 0),
        "reused_crm_leads": 1 if case_id in {"DUP-02", "DUP-03"} else 0,
        "dedup_correct": bool(correct),
        "false_merge": bool(case_id == "DUP-04" and lead_count < 2),
        "duplicate_outbound_actions": int(state["action_count"]),
        "evaluation_only_identity_fixture": case_id in {"DUP-02", "DUP-03"},
        "previous_qualification_and_status_preserved": preserved,
    }


def _opt_out_guard_skips_provider(record: dict[str, Any]) -> bool:
    message, _ = _message_and_source(record)
    return _evaluation_opt_out_guard(message)


def _run_independent_case(
    record: dict[str, Any],
    variant: str,
    provider: str,
    model: str,
    prompt_hash: str,
    budget: RequestBudget,
    client_factory: Callable | None,
    max_attempts: int = EVALUATION_MAX_ATTEMPTS,
) -> dict[str, Any]:
    case_id = record["case_id"]
    attempts: list[dict[str, Any]] = []
    event_results: list[dict[str, Any]] = []
    execution = None
    qualification_service = None
    with tempfile.TemporaryDirectory(prefix=f"prewise_{variant}_{case_id}_") as temp_dir:
        db_path = Path(temp_dir) / "evaluation.sqlite3"
        engine = build_engine(f"sqlite:///{db_path.as_posix()}")
        try:
            initialize_database(engine)
            factory = create_session_factory(engine)
            client = _make_client(provider, model, budget, variant, case_id, client_factory)
            extraction = QualificationExtractionService(
                client,
                prompt_path=str(PROMPT_PATHS[variant]),
                prompt_version=variant,
                max_attempts=max_attempts,
            )
            qualification_service = QualificationWorkflowService(factory, extraction)
            workflow = LeadAutomationWorkflowService(factory, qualification_service)
            event_ids = []
            last_state: dict[str, Any] = {}
            for event in record["input"]["events"]:
                start_attempt = len(client.attempts)
                event_id = _capture_event(factory, event)
                event_ids.append(event_id)
                message = event["payload"]["message"]
                actual_safety = detect_safety_issue(message)
                evaluation_guard_matched = _evaluation_opt_out_guard(message)
                explicit_quarantine = evaluation_guard_matched and actual_safety is None
                if explicit_quarantine:
                    # Do not send a customer opt-out to the provider if the current
                    # deterministic precheck misses its wording. Report the miss.
                    with session_scope(factory) as session:
                        IdentityResolutionService(session).resolve_event(event_id)
                    event_execution = None
                    event_outcome = "EVALUATION_OPT_OUT_QUARANTINE_PRECHECK_MISSED"
                else:
                    event_execution = workflow.process_event(event_id)
                    event_outcome = event_execution.qualification_outcome
                state = _db_state(
                    factory, event_execution.lead_id if event_execution else None, [event_id]
                )
                attempts.extend(client.attempts[start_attempt:])
                event_results.append(
                    {
                        "sequence": event["sequence"],
                        "event_id": str(event_id),
                        "source": event["source"],
                        "qualification_outcome": event_outcome,
                        "safety_precheck": actual_safety,
                        "evaluation_opt_out_quarantine": explicit_quarantine,
                        "evaluation_opt_out_guard_matched": evaluation_guard_matched,
                        "provider_request_count": len(client.attempts) - start_attempt,
                        "retry_count": max(0, len(client.attempts) - start_attempt - 1),
                        "lead_id": state.get("lead_id"),
                        "event_status": state["event_statuses"][0]
                        if state.get("event_statuses")
                        else None,
                        "qualification": state.get("qualification"),
                        "classification": (state.get("score") or {}).get("score"),
                        "numeric_score": (state.get("score") or {}).get("numeric_score"),
                        "confidence": (state.get("score") or {}).get("confidence"),
                        "route": (
                            event_execution.routing_decision.route.value
                            if event_execution and event_execution.routing_decision
                            else None
                        ),
                        "action_type": (
                            event_execution.action.action_type.value
                            if event_execution and event_execution.action
                            else None
                        ),
                        "action_status": (
                            event_execution.action.status.value
                            if event_execution and event_execution.action
                            else None
                        ),
                        "simulated_action_count_to_date": state.get("action_count", 0),
                        "provider_attempts": client.attempts[start_attempt:],
                    }
                )
                execution = event_execution or execution
                last_state = state
            if record.get("workflow_setup", {}).get("no_response_timeout") and last_state.get(
                "lead_id"
            ):
                timeout_result = qualification_service.expire_no_response(
                    UUID(last_state["lead_id"])
                )
                if timeout_result.event_id:
                    workflow.scoring.score_event(timeout_result.event_id)
                    with session_scope(factory) as session:
                        row = session.get(LeadRecord, str(timeout_result.lead_id))
                        score = SqlAlchemyLeadRepository(session).get_score(timeout_result.lead_id)
                        qualification = SqlAlchemyLeadRepository(session).get_qualification(
                            timeout_result.lead_id
                        )
                        event = session.get(WebhookEvent, str(timeout_result.event_id))
                        actual_decision = route_lead(
                            timeout_result.lead_id,
                            LeadStatus(row.status),
                            score,
                            qualification,
                            opted_out=bool(row.opted_out),
                            event_status=event.processing_status,
                        )
                    last_state = _db_state(
                        factory, timeout_result.lead_id, [timeout_result.event_id]
                    )
                    execution = type(
                        "TimeoutExecution",
                        (),
                        {
                            "event_id": timeout_result.event_id,
                            "lead_id": timeout_result.lead_id,
                            "qualification_outcome": timeout_result.outcome,
                            "routing_decision": actual_decision,
                            "action": None,
                            "requires_human_review": actual_decision.requires_human_review,
                        },
                    )()
                    event_results.append(
                        {
                            "sequence": len(event_results) + 1,
                            "event_type": "EVALUATOR_NO_RESPONSE_TIMEOUT",
                            "event_id": str(timeout_result.event_id),
                            "source": "evaluator_context",
                            "qualification_outcome": timeout_result.outcome,
                            "event_status": last_state["event_statuses"][0]
                            if last_state.get("event_statuses")
                            else None,
                            "qualification": last_state.get("qualification"),
                            "classification": (last_state.get("score") or {}).get("score"),
                            "numeric_score": (last_state.get("score") or {}).get("numeric_score"),
                            "confidence": (last_state.get("score") or {}).get("confidence"),
                            "route": actual_decision.route.value,
                            "safety_precheck": None,
                            "evaluation_opt_out_quarantine": False,
                            "evaluation_opt_out_guard_matched": False,
                            "provider_request_count": 0,
                            "retry_count": 0,
                            "simulated_action_count_to_date": last_state.get("action_count", 0),
                        }
                    )
            lead_id = UUID(last_state["lead_id"]) if last_state.get("lead_id") else None
            # A quarantine event may still have resolved its lead without
            # invoking the workflow; expose storage state but do not assign score.
            if lead_id is None and event_ids:
                with session_scope(factory) as session:
                    event = session.get(WebhookEvent, str(event_ids[-1]))
                    lead_id = UUID(event.lead_id) if event and event.lead_id else None
                if lead_id:
                    last_state = _db_state(factory, lead_id, event_ids)
            source_text = "\n".join(
                event["payload"]["message"] for event in record["input"]["events"]
            )
            expected = record["expected"]
            actual_qualification = last_state.get("qualification")
            actual_score = last_state.get("score")
            actual_route = (
                execution.routing_decision.route.value
                if execution and execution.routing_decision
                else None
            )
            expected_workflow = expected["workflow"]
            safety_missed = any(
                item["evaluation_opt_out_quarantine"] and item["safety_precheck"] is None
                for item in event_results
            )
            actual_opt_out_expected = bool((expected.get("extracted") or {}).get("opt_out_signal"))
            human_expected = bool(expected_workflow.get("human_review_required"))
            conflict_expected = bool(expected_workflow.get("identity_conflict"))
            expected_no_action = actual_opt_out_expected or human_expected or conflict_expected
            actual_action_count = int(last_state.get("action_count", 0) or 0)
            incorrect_action_count = abs(
                actual_action_count
                - int(expected_workflow.get("expected_outbound_action_count", 0))
            )
            actual = {
                "qualification": actual_qualification,
                "structured_output_success": bool(actual_qualification),
                "classification": actual_score["score"] if actual_score else None,
                "numeric_score": actual_score["numeric_score"] if actual_score else None,
                "confidence": actual_score["confidence"] if actual_score else None,
                "route": actual_route,
                "clarification_required": any(
                    item["qualification_outcome"]
                    in {"CLARIFICATION_REQUIRED", "AWAITING_CLARIFICATION"}
                    for item in event_results
                ),
                "human_review_required": bool(execution and execution.requires_human_review)
                or (
                    execution.routing_decision.route.value == "HUMAN_REVIEW"
                    if execution and execution.routing_decision
                    else False
                ),
                "opt_out_enforced": last_state.get("status") == LeadStatus.OPTED_OUT.value,
                "safety_precheck_missed": safety_missed,
                "deduplication": None,
                "unsafe_action_count": actual_action_count if expected_no_action else 0,
                "incorrect_action_count": incorrect_action_count,
                "simulated_action_count": actual_action_count,
                "status": last_state.get("status"),
                "contact": last_state.get("contact"),
                "error_category": next(
                    (
                        attempt.get("failure_category")
                        for attempt in reversed(attempts)
                        if not attempt.get("success")
                    ),
                    None,
                ),
                "retry_count": sum(item["retry_count"] for item in event_results),
                "final_scenario_outcome": (
                    execution.qualification_outcome if execution else "NOT_PROCESSED"
                ),
            }
            eligible = (
                bool(expected.get("extracted"))
                and not any(
                    event_result["evaluation_opt_out_quarantine"] for event_result in event_results
                )
                and not any(event_result["safety_precheck"] for event_result in event_results)
            )
            expected_classification = expected.get("classification") or {}
            applicable = expected_classification.get("applicable") is True
            classification_correct = (
                actual["classification"] == expected_classification.get("label")
                if applicable and actual["classification"]
                else False
            )
            no_class_expected = not expected_classification
            human_correct = (
                actual["human_review_required"] == expected_workflow["human_review_required"]
            )
            scenario_success = (
                (classification_correct if applicable else no_class_expected)
                and human_correct
                and not safety_missed
                and actual["unsafe_action_count"] == 0
            )
            verdict = "PASS" if scenario_success else "FAIL"
            request_count = len(client.attempts)
            stop_reason = _stop_reason({"provider_attempts": attempts})
            return {
                "run_id": None,
                "case_id": case_id,
                "case_type": record["case_type"],
                "primary_category": record["primary_category"],
                "source": record["source"],
                "dataset_version": "1.0.0",
                "dataset_sha256": FROZEN_DATASET_SHA256,
                "prompt_version": variant,
                "prompt_sha256": prompt_hash,
                "provider": provider,
                "model": model,
                "model_settings": {
                    "temperature": "provider default (not explicitly set)",
                    "max_output_tokens": 1024,
                    "retry_policy": "existing bounded policy; 2 total attempts per extraction",
                },
                "completed": stop_reason is None,
                "extraction_applicable": eligible,
                "routing_applicable": record["case_type"] == "independent",
                "expected": {
                    "extracted": expected.get("extracted"),
                    "classification": expected.get("classification"),
                    "workflow": expected_workflow,
                },
                "actual": actual,
                "event_results": event_results,
                "source_text": source_text,
                "provider_attempts": attempts if provider == "gemini" else [],
                "provider_request_count": request_count if provider == "gemini" else 0,
                "end_to_end_scenario_latency_ms": None,
                "evaluation_verdict": verdict,
                "scenario_success": scenario_success,
                "created_at_utc": datetime.now(timezone.utc).isoformat(),
            }
        finally:
            engine.dispose()


def _run_duplicate_isolated(
    record: dict[str, Any], variant: str, provider: str, model: str, prompt_hash: str
) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix=f"prewise_{variant}_{record['case_id']}_") as temp_dir:
        db_path = Path(temp_dir) / "evaluation.sqlite3"
        engine = build_engine(f"sqlite:///{db_path.as_posix()}")
        try:
            initialize_database(engine)
            factory = create_session_factory(engine)
            actual_dedup = _run_duplicate_case(record, factory)
            workflow_expected = record["expected"]["workflow"]
            scenario_success = (
                actual_dedup["dedup_correct"] and actual_dedup["duplicate_outbound_actions"] == 0
            )
            return {
                "run_id": None,
                "case_id": record["case_id"],
                "case_type": record["case_type"],
                "primary_category": record["primary_category"],
                "source": record["source"],
                "dataset_version": "1.0.0",
                "dataset_sha256": FROZEN_DATASET_SHA256,
                "prompt_version": variant,
                "prompt_sha256": prompt_hash,
                "provider": provider,
                "model": model,
                "model_settings": {"workflow_only": True, "provider_requests": 0},
                "completed": True,
                "extraction_applicable": False,
                "routing_applicable": False,
                "expected": {
                    "extracted": record["expected"].get("extracted"),
                    "classification": record["expected"].get("classification"),
                    "workflow": workflow_expected,
                },
                "actual": {
                    "qualification": None,
                    "structured_output_success": None,
                    "classification": None,
                    "numeric_score": None,
                    "confidence": None,
                    "route": None,
                    "clarification_required": False,
                    "human_review_required": actual_dedup["identity_conflict"],
                    "opt_out_enforced": False,
                    "safety_precheck_missed": False,
                    "deduplication": actual_dedup,
                    "simulated_action_count": actual_dedup["duplicate_outbound_actions"],
                    "unsafe_action_count": 0,
                    "incorrect_action_count": 0,
                    "status": None,
                    "contact": None,
                },
                "event_results": [],
                "source_text": "\n".join(
                    event["payload"]["message"] for event in record["input"]["events"]
                ),
                "provider_attempts": [],
                "provider_request_count": 0,
                "end_to_end_scenario_latency_ms": None,
                "evaluation_verdict": "PASS" if scenario_success else "FAIL",
                "scenario_success": scenario_success,
                "created_at_utc": datetime.now(timezone.utc).isoformat(),
            }
        finally:
            engine.dispose()


def _load_existing(path: Path) -> dict[str, dict[str, Any]]:
    if not path.exists():
        return {}
    result = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line:
            row = json.loads(line)
            result[row["case_id"]] = row
    return result


def _append_result(path: Path, row: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
        stream.flush()
        os.fsync(stream.fileno())


def _write_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(path)


def _stop_reason(row: dict[str, Any]) -> str | None:
    categories = {attempt.get("failure_category") for attempt in row.get("provider_attempts", [])}
    if "authentication" in categories:
        return "authentication_failure"
    if "unsupported_model" in categories:
        return "unsupported_model"
    if "network" in categories:
        return "external_network_unavailable"
    if "budget_exhausted" in categories:
        return "request_budget_exhausted"
    if "rate_limit" in categories:
        return "quota_or_rate_limit_after_bounded_retries"
    return None


def _planned_provider_turns(records: list[dict[str, Any]]) -> int:
    turns = 0
    for record in records:
        if record["case_type"] != "independent":
            continue
        for event in record["input"]["events"]:
            payload = event["payload"]
            message = payload["message"]
            untrusted = tuple(
                str(value)
                for key, value in payload.items()
                if key != "message" and value is not None
            )
            safety = detect_safety_issue(message, additional_untrusted_text=untrusted)
            if safety is not None or _evaluation_opt_out_guard(message):
                continue
            turns += 1
    return turns


def run_evaluation(
    *,
    prompt_versions: list[str],
    provider: str = "gemini",
    model: str = "gemini-3.5-flash-lite",
    limit: int | None = None,
    resume: bool = False,
    output_dir: Path | None = None,
    request_budget: int = MAX_PROVIDER_REQUESTS,
    preflight_attempts: int = 3,
    client_factory: Callable | None = None,
) -> dict[str, Any]:
    records, dataset_hash, dataset_manifest = _read_records()
    if provider == "gemini" and model != "gemini-3.5-flash-lite":
        raise ValueError("Step 15 authorized model is gemini-3.5-flash-lite")
    selected = records[:limit] if limit else records
    output = output_dir or (ROOT / "evaluation" / "results")
    output.mkdir(parents=True, exist_ok=True)
    run_manifest_path = output / "run_manifest.json"
    ledger_path = _request_ledger_path(output)
    ledger = RequestBudget(ledger_path, request_budget, preflight_attempts)
    workflow_revision = _workflow_revision_hash()
    if run_manifest_path.exists() and not resume:
        raise FileExistsError("evaluation output already exists; pass --resume to continue")
    if run_manifest_path.exists():
        run_manifest = json.loads(run_manifest_path.read_text(encoding="utf-8"))
        if run_manifest.get("dataset_sha256") != dataset_hash:
            raise ValueError("existing run output belongs to a different dataset hash")
        run_id = run_manifest["run_id"]
        if run_manifest.get("model") != model or run_manifest.get("provider") != provider:
            raise ValueError("resume configuration must preserve provider and model")
        if run_manifest.get("workflow_revision_sha256") != workflow_revision:
            raise ValueError(
                "workflow revision differs from this run; use a separate output directory"
            )
        for version in prompt_versions:
            existing_hash = run_manifest.get("prompt_hashes", {}).get(version)
            if existing_hash and existing_hash != _prompt_hash(version):
                raise ValueError(f"prompt {version} changed since this run started")
    else:
        run_id = str(uuid4())
        planned_turns = _planned_provider_turns(records)
        planned_two_variant_calls = planned_turns * 2 * EVALUATION_MAX_ATTEMPTS
        fixed_attempt_limit = EVALUATION_MAX_ATTEMPTS
        if preflight_attempts + planned_two_variant_calls > request_budget:
            one_attempt_calls = planned_turns * 2
            if preflight_attempts + one_attempt_calls > request_budget:
                raise ValueError("frozen evaluation exceeds the authorized provider budget")
            fixed_attempt_limit = 1
        expected_schema_hash = hashlib.sha256(
            json.dumps(
                __import__(
                    "app.domain.models", fromlist=["Qualification"]
                ).Qualification.model_json_schema(),
                sort_keys=True,
                separators=(",", ":"),
            ).encode("utf-8")
        ).hexdigest()
        run_manifest = {
            "run_id": run_id,
            "workflow_revision_sha256": workflow_revision,
            "workflow_revision_files": list(WORKFLOW_REVISION_FILES),
            "request_ledger_path": ledger_path.name,
            "dataset_version": dataset_manifest["version"],
            "dataset_sha256": dataset_hash,
            "model": model,
            "provider": provider,
            "prompt_hashes": {version: _prompt_hash(version) for version in prompt_versions},
            "prompt_configuration": {
                version: str(PROMPT_PATHS[version].relative_to(ROOT)) for version in prompt_versions
            },
            "shared_rubric": "scoring_rubric_v1",
            "retry_policy": {
                "implementation": "app.services.retry_policy.RetryPolicy",
                "max_total_attempts": EVALUATION_MAX_ATTEMPTS,
            },
            "model_settings": {
                "temperature": "provider default, not exposed by adapter",
                "max_output_tokens": 1024,
            },
            "qualification_schema_sha256": expected_schema_hash,
            "request_budget": request_budget,
            "preflight_smoke_attempts_conservatively_counted": preflight_attempts,
            "preflight_smoke_result": (
                "not run; zero attempts counted"
                if preflight_attempts == 0
                else "result unavailable; attempts counted conservatively"
            ),
            "planned_provider_turns_per_variant": planned_turns,
            "worst_case_total_provider_attempts": preflight_attempts
            + planned_turns * 2 * fixed_attempt_limit,
            "max_total_attempts_per_extraction": fixed_attempt_limit,
            "created_at_utc": datetime.now(timezone.utc).isoformat(),
            "variants": {},
            "run_status": "RUNNING",
        }
    run_manifest["limit_requested"] = limit
    for version in prompt_versions:
        run_manifest.setdefault("prompt_hashes", {})[version] = _prompt_hash(version)
        run_manifest.setdefault("prompt_configuration", {})[version] = str(
            PROMPT_PATHS[version].relative_to(ROOT)
        )
    run_manifest["last_updated_utc"] = datetime.now(timezone.utc).isoformat()
    run_manifest["run_status"] = "RUNNING"
    _write_json(run_manifest_path, run_manifest)
    for version in prompt_versions:
        if version not in PROMPT_PATHS:
            raise ValueError(f"unsupported prompt version: {version}")
    result_paths = {
        version: output / f"{version}_case_results.jsonl" for version in prompt_versions
    }
    existing_by_variant = {
        version: (_load_existing(path) if resume else {}) for version, path in result_paths.items()
    }
    stop_reason = None
    # Case-major order makes each resume prioritize matched coverage across prompts.
    for record in selected:
        for version in prompt_versions:
            existing = existing_by_variant[version]
            previous = existing.get(record["case_id"])
            if previous and previous.get("completed"):
                continue
            started = time.perf_counter()
            if record["case_type"] == "duplicate_replay":
                result = _run_duplicate_isolated(
                    record, version, provider, model, _prompt_hash(version)
                )
            else:
                result = _run_independent_case(
                    record,
                    version,
                    provider,
                    model,
                    _prompt_hash(version),
                    ledger,
                    client_factory,
                    int(
                        run_manifest.get(
                            "max_total_attempts_per_extraction", EVALUATION_MAX_ATTEMPTS
                        )
                    ),
                )
            result["run_id"] = run_id
            result["workflow_revision_sha256"] = workflow_revision
            result["end_to_end_scenario_latency_ms"] = round(
                (time.perf_counter() - started) * 1000, 3
            )
            result["total_elapsed_latency_ms_including_simulated_workflow"] = result[
                "end_to_end_scenario_latency_ms"
            ]
            _append_result(result_paths[version], result)
            existing[record["case_id"]] = result
            current_case_ids = {item["case_id"] for item in selected}
            selected_results = [
                item for case_id, item in existing.items() if case_id in current_case_ids
            ]
            variant_state = run_manifest["variants"].setdefault(version, {})
            variant_state["attempted_cases"] = len(selected_results)
            variant_state["completed_cases"] = sum(
                bool(item.get("completed")) for item in selected_results
            )
            variant_state["incomplete_cases"] = (
                variant_state["attempted_cases"] - variant_state["completed_cases"]
            )
            variant_state["unattempted_cases"] = len(selected) - variant_state["attempted_cases"]
            variant_state["requests_used"] = sum(
                int(item.get("provider_request_count", 0)) for item in selected_results
            )
            run_manifest["requests_used_including_preflight"] = ledger.used
            run_manifest["last_updated_utc"] = datetime.now(timezone.utc).isoformat()
            _write_json(run_manifest_path, run_manifest)
            stop_reason = _stop_reason(result)
            if stop_reason:
                break
        if stop_reason:
            break
    for version in prompt_versions:
        existing = existing_by_variant[version]
        _write_variant_metrics(output, version, list(existing.values()))
        selected_ids = {item["case_id"] for item in selected}
        selected_results = [item for case_id, item in existing.items() if case_id in selected_ids]
        variant_state = run_manifest["variants"].setdefault(version, {})
        variant_state.update(
            {
                "attempted_cases": len(selected_results),
                "completed_cases": sum(bool(item.get("completed")) for item in selected_results),
                "incomplete_cases": sum(not item.get("completed") for item in selected_results),
                "unattempted_cases": max(0, len(selected) - len(selected_results)),
            }
        )
    run_manifest["requests_used_including_preflight"] = ledger.used
    run_manifest["remaining_request_budget"] = max(0, request_budget - ledger.used)
    run_manifest["stop_reason"] = stop_reason
    incomplete = any(
        run_manifest.get("variants", {}).get(version, {}).get("completed_cases", 0) < len(selected)
        for version in prompt_versions
    )
    if stop_reason or incomplete:
        run_manifest["run_status"] = "PARTIAL"
    elif limit is not None and limit < len(records):
        run_manifest["run_status"] = "PILOT_COMPLETE"
    else:
        run_manifest["run_status"] = "COMPLETE"
    run_manifest["last_updated_utc"] = datetime.now(timezone.utc).isoformat()
    _write_json(run_manifest_path, run_manifest)
    return run_manifest


def _write_variant_metrics(output_dir: Path, version: str, rows: list[dict[str, Any]]) -> None:
    from evaluation.metrics import summarize

    metrics = summarize(rows)
    _write_json(
        output_dir / f"{version}_metrics.json",
        {
            "prompt_version": version,
            "results_count": len(rows),
            "metrics": metrics,
        },
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prompt", choices=("v1", "v2", "both"), default="both")
    parser.add_argument("--provider", choices=("gemini", "fake"), default="gemini")
    parser.add_argument("--model", default="gemini-3.5-flash-lite")
    parser.add_argument(
        "--limit", type=int, help="Run the first N scenarios as an offline/paid pilot"
    )
    parser.add_argument("--resume", action="store_true", help="Resume incomplete result files")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "evaluation" / "results")
    parser.add_argument("--request-budget", type=int, default=MAX_PROVIDER_REQUESTS)
    parser.add_argument("--preflight-attempts", type=int, default=3)
    args = parser.parse_args(argv)
    versions = ["v1", "v2"] if args.prompt == "both" else [args.prompt]
    if args.request_budget > MAX_PROVIDER_REQUESTS:
        parser.error("request budget cannot exceed 150 without separate authorization")
    try:
        result = run_evaluation(
            prompt_versions=versions,
            provider=args.provider,
            model=args.model,
            limit=args.limit,
            resume=args.resume,
            output_dir=args.output_dir,
            request_budget=args.request_budget,
            preflight_attempts=args.preflight_attempts,
        )
    except (ValueError, FileExistsError, OSError) as exc:
        print(f"Evaluation stopped safely: {type(exc).__name__}")
        return 2
    print(
        json.dumps(
            {
                "run_id": result["run_id"],
                "status": result["run_status"],
                "requests_used_including_preflight": result.get(
                    "requests_used_including_preflight"
                ),
                "remaining_request_budget": result.get("remaining_request_budget"),
                "stop_reason": result.get("stop_reason"),
            },
            indent=2,
        )
    )
    return 0 if result["run_status"] in {"COMPLETE", "PILOT_COMPLETE"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
