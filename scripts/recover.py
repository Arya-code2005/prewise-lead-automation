"""Inspect and safely recover Step 12 local workflow failures."""

import argparse
import json
from datetime import datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy import select

from app.adapters.llm.factory import create_llm_client
from app.domain.enums import LeadScore, LeadSource, LeadStatus
from app.domain.models import Contact, NormalizedLead, Qualification
from app.repositories.database import (
    build_engine,
    create_session_factory,
    initialize_database,
    session_scope,
)
from app.repositories.models import ErrorQueueRecord, LeadRecord, OutboundAction
from app.repositories.supporting import ErrorQueueRepository
from app.services.action_orchestration import ActionOrchestrationService
from app.services.message_templates import warm_followup_message
from app.services.qualification_extraction import QualificationExtractionService
from app.services.qualification_workflow import QualificationWorkflowService
from app.services.retry_policy import RetryPolicy, RetrySettings


def _iso(value):
    if value is None:
        return None
    if value.tzinfo is None or value.utcoffset() is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.isoformat()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database-url", help="Isolated SQLite database URL (or DATABASE_URL)")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list", help="List unresolved errors")
    inspect_cmd = sub.add_parser("inspect", help="Inspect one error record")
    inspect_cmd.add_argument("error_id", type=UUID)
    retry_cmd = sub.add_parser("retry", help="Retry one due eligible error")
    retry_cmd.add_argument("error_id", type=UUID)
    batch_cmd = sub.add_parser("batch", help="Process a bounded batch of due errors")
    batch_cmd.add_argument("--limit", type=int, default=10)
    batch_cmd.add_argument("--dry-run", action="store_true")
    stale_cmd = sub.add_parser("recover-stale-qualification")
    stale_cmd.add_argument("event_id", type=UUID)
    stale_cmd.add_argument("--stale-after-seconds", type=int, default=900)
    pending_cmd = sub.add_parser("scan-pending", help="Escalate old ambiguous PENDING actions")
    pending_cmd.add_argument("--older-than-seconds", type=int, default=300)
    demo = sub.add_parser("demo-failure", help="Create one synthetic failed follow-up")
    demo.add_argument("--retry-exhaustion", action="store_true")

    args = parser.parse_args()
    engine = build_engine(args.database_url)
    try:
        initialize_database(engine)
        factory = create_session_factory(engine)
        policy = (
            RetryPolicy(
                RetrySettings(max_attempts=3, initial_delay_seconds=0, max_delay_seconds=0)
            )
            if args.command == "demo-failure" and args.retry_exhaustion
            else RetryPolicy()
        )
        actions = ActionOrchestrationService(
            factory, messaging_failure_mode=True, retry_policy=policy
        )

        if args.command == "demo-failure":
            lead_id = NormalizedLead(
                lead_id=uuid4(),
                source=LeadSource.WEBSITE,
                received_at=datetime.now(timezone.utc),
                message="Synthetic retry demonstration lead",
                contact={"name": "Taylor Example", "email": "taylor@example.test"},
            ).lead_id
            with session_scope(factory) as session:
                existing = session.get(LeadRecord, str(lead_id))
                if existing is None:
                    session.add(
                        LeadRecord(
                            id=str(lead_id),
                            source=LeadSource.WEBSITE.value,
                            source_event_id=None,
                            name="Taylor Example",
                            email="taylor@example.test",
                            message="Synthetic retry demonstration lead",
                            status=LeadStatus.SCORED.value,
                            classification=LeadScore.WARM.value,
                            numeric_score=5,
                            score_reason="Synthetic demo",
                            confidence=0.9,
                            score_signals=[],
                            rubric_version="v1",
                            opted_out=False,
                            metadata_json={},
                            received_at=datetime.now(timezone.utc),
                        )
                    )
            result = actions.send_message(
                lead_id,
                None,
                warm_followup_message(
                    Contact(name="Taylor Example"),
                    Qualification(need="website redesign"),
                ),
                "email:taylor@example.test",
            )
            with factory() as session:
                action = session.scalar(
                    select(OutboundAction).where(
                        OutboundAction.idempotency_key == result.idempotency_key
                    )
                )
                action_id = UUID(action.id)
                failure_id = session.scalar(
                    select(ErrorQueueRecord.id).where(ErrorQueueRecord.action_id == action.id)
                )
            print(
                json.dumps(
                    {
                        "action_id": str(action_id),
                        "error_id": failure_id,
                        "status": result.status.value,
                    }
                )
            )
            if args.retry_exhaustion:
                for _ in range(3):
                    recovered = actions.retry_action(action_id)
                    print(json.dumps({"recovery": recovered.outcome}))
            return 0

        if args.command == "list":
            with factory() as session:
                rows = ErrorQueueRepository(session).unresolved(100)
                print(json.dumps([_serialize_error(row) for row in rows], indent=2))
            return 0

        if args.command == "inspect":
            with factory() as session:
                row = ErrorQueueRepository(session).get(args.error_id)
                if row is None:
                    parser.error("error record not found")
                print(json.dumps(_serialize_error(row), indent=2))
            return 0

        if args.command == "retry":
            record = _get_error(factory, args.error_id)
            if record is None:
                parser.error("error record not found")
            outcome = _retry_record(record, actions, factory, args.error_id)
            print(json.dumps({"outcome": outcome}))
            return 0

        if args.command == "batch":
            limit = max(1, min(args.limit, 100))
            now = datetime.now(timezone.utc)
            with factory() as session:
                rows = session.scalars(
                    select(ErrorQueueRecord)
                    .where(
                        ErrorQueueRecord.failure_status == "PENDING",
                        ErrorQueueRecord.retry_eligible_at <= now,
                    )
                    .order_by(ErrorQueueRecord.retry_eligible_at)
                    .limit(limit)
                ).all()
                targets = [
                    (UUID(row.id), row.action_id, row.event_id, row.operation_type) for row in rows
                ]
            outcomes = []
            for error_id, action_id, event_id, operation in targets:
                if args.dry_run:
                    outcomes.append({"error_id": str(error_id), "would_retry": True})
                    continue
                outcome = _retry_fields(action_id, event_id, operation, actions, factory, error_id)
                outcomes.append({"error_id": str(error_id), "outcome": outcome})
            print(json.dumps(outcomes, indent=2))
            return 0

        if args.command == "recover-stale-qualification":
            client = create_llm_client()
            service = QualificationWorkflowService(factory, QualificationExtractionService(client))
            result = service.recover_stale_event(args.event_id, args.stale_after_seconds)
            print(
                json.dumps(
                    {
                        "outcome": result.outcome,
                        "lead_id": str(result.lead_id) if result.lead_id else None,
                    }
                )
            )
            return 0

        if args.command == "scan-pending":
            cutoff = datetime.now(timezone.utc).timestamp() - max(1, args.older_than_seconds)
            with factory() as session:
                pending = session.scalars(
                    select(OutboundAction).where(OutboundAction.status == "PENDING")
                ).all()
                action_ids = []
                for action in pending:
                    updated = action.updated_at
                    if updated.tzinfo is None or updated.utcoffset() is None:
                        updated = updated.replace(tzinfo=timezone.utc)
                    if updated.timestamp() <= cutoff:
                        action_ids.append(UUID(action.id))
            results = [
                {"action_id": str(action_id), "outcome": actions.retry_action(action_id).outcome}
                for action_id in action_ids[:100]
            ]
            print(json.dumps(results, indent=2))
            return 0
    finally:
        engine.dispose()
    return 1


def _serialize_error(row):
    return {
        "error_id": row.id,
        "lead_id": row.lead_id,
        "event_id": row.event_id,
        "action_id": row.action_id,
        "operation": row.operation_type,
        "category": row.error_code,
        "description": row.description,
        "attempt": row.attempt_count,
        "max_attempts": row.max_attempts,
        "retry_eligible_at": _iso(row.retry_eligible_at),
        "status": row.failure_status,
        "metadata": row.recovery_metadata,
    }


def _get_error(factory, error_id):
    with factory() as session:
        row = ErrorQueueRepository(session).get(error_id)
        if row is None:
            return None
        return (
            row.action_id,
            row.event_id,
            row.operation_type,
            row.failure_status,
            row.retry_eligible_at,
        )


def _retry_record(record, actions, factory, error_id):
    action_id, event_id, operation, status, due = record
    if status != "PENDING":
        return "ERROR_NOT_RETRYABLE"
    if due:
        if due.tzinfo is None or due.utcoffset() is None:
            due = due.replace(tzinfo=timezone.utc)
        if due > datetime.now(timezone.utc):
            return "RETRY_NOT_DUE"
    return _retry_fields(action_id, event_id, operation, actions, factory, error_id)


def _retry_fields(action_id, event_id, operation, actions, factory, error_id):
    if action_id:
        return actions.retry_action(UUID(action_id)).outcome
    if event_id and operation == "QUALIFICATION_INTERRUPTED":
        service = QualificationWorkflowService(
            factory, QualificationExtractionService(create_llm_client())
        )
        return service.recover_stale_event(UUID(event_id)).outcome
    if event_id and operation == "QUALIFICATION_RETRY":
        service = QualificationWorkflowService(
            factory, QualificationExtractionService(create_llm_client())
        )
        return service.retry_deferred_event(UUID(event_id)).outcome
    return "NO_SAFE_RETRY_HANDLER"


if __name__ == "__main__":
    raise SystemExit(main())
