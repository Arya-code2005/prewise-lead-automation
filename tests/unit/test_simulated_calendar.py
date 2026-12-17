from datetime import datetime, timezone
from uuid import uuid4

import pytest

from app.adapters.calendar.simulated import SimulatedCalendarClient
from app.domain.enums import ActionStatus


def bounds():
    return (
        datetime(2027, 1, 1, tzinfo=timezone.utc),
        datetime(2027, 1, 31, tzinfo=timezone.utc),
    )


def test_available_slots_are_synthetic_and_booking_is_idempotent():
    client = SimulatedCalendarClient()
    lead_id = uuid4()
    slots = client.available_slots(*bounds())
    assert slots == client.available_slots(*bounds()) == sorted(slots)
    slot = slots[0]
    result = client.book(lead_id, slot, f"calendar:{lead_id}:{slot.isoformat()}")
    replay = client.book(lead_id, slot, f"calendar:{lead_id}:{slot.isoformat()}")
    assert result.status == ActionStatus.SUCCESS
    assert result.external_reference.startswith("sim-booking-")
    assert "SIMULATED_TEAMS" in result.message
    assert result == replay
    assert client.booking_count == 1
    assert slot not in client.available_slots(*bounds())


def test_calendar_rejects_unavailable_and_double_booked_slots():
    client = SimulatedCalendarClient()
    first_lead, second_lead = uuid4(), uuid4()
    slot = client.available_slots(*bounds())[0]
    first = client.book(first_lead, slot, f"calendar:slot:{slot.isoformat()}")
    second = client.book(second_lead, slot, f"calendar:other:{slot.isoformat()}")
    assert first.status == ActionStatus.SUCCESS
    assert second.status == ActionStatus.FAILED
    assert second.error == "selected simulated slot is unavailable"


def test_calendar_failure_mode_does_not_reserve_slot():
    client = SimulatedCalendarClient(failure_mode=True)
    lead_id = uuid4()
    slot = client.available_slots(*bounds())[0]
    failed = client.book(lead_id, slot, "failure")
    assert failed.status == ActionStatus.FAILED
    assert failed.external_reference is None
    assert slot in client.available_slots(*bounds())


def test_calendar_requires_aware_range_and_selection():
    client = SimulatedCalendarClient()
    with pytest.raises(ValueError, match="timezone-aware"):
        client.available_slots(datetime(2027, 1, 1), datetime(2027, 1, 2))
    with pytest.raises(ValueError, match="timezone-aware"):
        client.book(uuid4(), datetime(2027, 1, 5), "key")
