import pytest

from app.domain.enums import LeadStatus as S
from app.domain.state_machine import (
    InvalidTransitionError,
    allowed_transitions,
    can_automate,
    can_transition,
    is_terminal,
    validate_transition,
)


def test_declared_transitions_are_allowed():
    for source in S:
        for target in allowed_transitions(source):
            assert can_transition(source, target)
            validate_transition(source, target)


@pytest.mark.parametrize(
    "source,target", [(S.NEW, S.SCORED), (S.CLOSED, S.NEW), (S.OPTED_OUT, S.QUALIFYING)]
)
def test_invalid_transitions_rejected(source, target):
    assert not can_transition(source, target)
    with pytest.raises(InvalidTransitionError):
        validate_transition(source, target)


def test_terminal_and_automation_policy():
    assert is_terminal(S.OPTED_OUT)
    assert not can_automate(S.OPTED_OUT)
    assert not can_automate(S.CLOSED)
    assert not can_automate(S.HANDED_OVER)
    assert not can_automate(S.BOOKED)
    assert not can_automate(S.NEW, opt_out_requested=True)
    assert can_automate(S.SCORED)
