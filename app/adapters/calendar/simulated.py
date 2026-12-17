"""Deterministic local calendar; availability is synthetic and never real."""

import hashlib
import json
import threading
from datetime import datetime, timezone
from typing import Callable
from uuid import UUID, uuid4

from app.domain.enums import ActionStatus, RouteType
from app.domain.models import ActionResult


class SimulatedCalendarClient:
    """CalendarClient-compatible test/demo adapter with process-local slot locking."""

    _SLOT_TIMES = (
        (2027, 1, 5, 10),
        (2027, 1, 5, 14),
        (2027, 1, 6, 10),
        (2027, 1, 7, 13),
    )

    def __init__(self, failure_mode: bool | Callable[[UUID, datetime], bool] = False):
        self.failure_mode = failure_mode
        self._booked: dict[datetime, str] = {}
        self._results: dict[str, ActionResult] = {}
        self._lock = threading.Lock()
        self.booking_count = 0

    def available_slots(self, start: datetime, end: datetime) -> list[datetime]:
        if start.tzinfo is None or end.tzinfo is None:
            raise ValueError("Calendar range must be timezone-aware")
        if end < start:
            raise ValueError("Calendar range end must be after start")
        with self._lock:
            return [
                slot
                for slot in sorted(self._synthetic_slots())
                if start <= slot <= end and slot not in self._booked
            ]

    def book(self, lead_id: UUID, slot: datetime, idempotency_key: str) -> ActionResult:
        if slot.tzinfo is None or slot.utcoffset() is None:
            raise ValueError("Selected slot must be timezone-aware")
        normalized = slot.astimezone(timezone.utc)
        if not idempotency_key.strip():
            raise ValueError("idempotency_key is required")
        with self._lock:
            previous = self._results.get(idempotency_key)
            if previous is not None:
                return previous
            unavailable = normalized not in self._synthetic_slots() or normalized in self._booked
            failed = unavailable or (
                self.failure_mode(lead_id, normalized)
                if callable(self.failure_mode)
                else self.failure_mode
            )
            self.booking_count += 1
            digest = hashlib.sha256(idempotency_key.encode("utf-8")).hexdigest()[:16]
            reference = f"sim-booking-{digest}"
            result = ActionResult(
                action_id=uuid4(),
                lead_id=lead_id,
                action_type=RouteType.BOOK_CONSULTATION,
                status=ActionStatus.FAILED if failed else ActionStatus.SUCCESS,
                idempotency_key=idempotency_key,
                message=json.dumps(
                    {
                        "slot": normalized.isoformat(),
                        "meeting_provider": "SIMULATED_TEAMS",
                        "meeting_reference": reference,
                    },
                    sort_keys=True,
                ),
                external_reference=None if failed else reference,
                error=(
                    "selected simulated slot is unavailable"
                    if unavailable
                    else "simulated calendar booking failure"
                    if failed
                    else None
                ),
                created_at=datetime.now(timezone.utc),
            )
            if not failed:
                self._booked[normalized] = idempotency_key
            self._results[idempotency_key] = result
            return result

    @classmethod
    def _synthetic_slots(cls) -> set[datetime]:
        return {
            datetime(year, month, day, hour, tzinfo=timezone.utc)
            for year, month, day, hour in cls._SLOT_TIMES
        }
