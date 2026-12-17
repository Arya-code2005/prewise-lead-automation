from uuid import uuid4

import pytest

from app.adapters.messaging.simulated import SimulatedMessagingClient
from app.domain.enums import ActionStatus, RouteType


def test_simulated_send_succeeds_and_is_idempotent():
    lead_id = uuid4()
    client = SimulatedMessagingClient(lead_id, action_type=RouteType.BOOK_CONSULTATION)
    first = client.send("Synthetic message", "email:person@example.test", "action-1")
    second = client.send("Synthetic message", "email:person@example.test", "action-1")
    assert first.status == ActionStatus.SUCCESS
    assert first.external_reference.startswith("sim-msg-")
    assert first.lead_id == lead_id
    assert first == second
    assert client.delivery_count == 1


def test_simulated_failure_is_configurable_and_idempotent():
    client = SimulatedMessagingClient(uuid4(), failure_mode=True)
    first = client.send("Synthetic message", "email:person@example.test", "failed-1")
    second = client.send("Synthetic message", "email:person@example.test", "failed-1")
    assert first.status == ActionStatus.FAILED
    assert first.external_reference is None
    assert first.error == "simulated delivery failure"
    assert first == second
    assert client.delivery_count == 1


@pytest.mark.parametrize(("message", "recipient"), [(" ", "email:x@example.test"), ("Hi", "")])
def test_simulated_message_requires_valid_content_and_recipient(message, recipient):
    with pytest.raises(ValueError):
        SimulatedMessagingClient(uuid4()).send(message, recipient, "key")
