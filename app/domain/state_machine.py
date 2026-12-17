from app.domain.enums import LeadStatus


class InvalidTransitionError(ValueError):
    pass


ALLOWED_TRANSITIONS: dict[LeadStatus, frozenset[LeadStatus]] = {
    LeadStatus.NEW: frozenset(
        {LeadStatus.QUALIFYING, LeadStatus.HANDED_OVER, LeadStatus.OPTED_OUT}
    ),
    LeadStatus.QUALIFYING: frozenset(
        {
            LeadStatus.AWAITING_CLARIFICATION,
            LeadStatus.SCORED,
            LeadStatus.HANDED_OVER,
            LeadStatus.OPTED_OUT,
        }
    ),
    LeadStatus.AWAITING_CLARIFICATION: frozenset(
        {LeadStatus.QUALIFYING, LeadStatus.SCORED, LeadStatus.HANDED_OVER, LeadStatus.OPTED_OUT}
    ),
    LeadStatus.SCORED: frozenset(
        {
            LeadStatus.FOLLOW_UP_SENT,
            LeadStatus.BOOKED,
            LeadStatus.HANDED_OVER,
            LeadStatus.CLOSED,
            LeadStatus.OPTED_OUT,
        }
    ),
    LeadStatus.FOLLOW_UP_SENT: frozenset(
        {LeadStatus.QUALIFYING, LeadStatus.HANDED_OVER, LeadStatus.CLOSED, LeadStatus.OPTED_OUT}
    ),
    LeadStatus.BOOKED: frozenset({LeadStatus.HANDED_OVER, LeadStatus.CLOSED, LeadStatus.OPTED_OUT}),
    LeadStatus.HANDED_OVER: frozenset({LeadStatus.CLOSED, LeadStatus.OPTED_OUT}),
    LeadStatus.CLOSED: frozenset({LeadStatus.OPTED_OUT}),
    LeadStatus.OPTED_OUT: frozenset(),
}


def allowed_transitions(status: LeadStatus) -> frozenset[LeadStatus]:
    return ALLOWED_TRANSITIONS[LeadStatus(status)]


def can_transition(current_status: LeadStatus, target_status: LeadStatus) -> bool:
    current, target = LeadStatus(current_status), LeadStatus(target_status)
    return target in allowed_transitions(current)


def validate_transition(current_status: LeadStatus, target_status: LeadStatus) -> None:
    if not can_transition(current_status, target_status):
        raise InvalidTransitionError(
            f"Transition {current_status} -> {target_status} is not allowed"
        )


def is_terminal(status: LeadStatus) -> bool:
    return not allowed_transitions(LeadStatus(status))


def can_automate(status: LeadStatus, opt_out_requested: bool = False) -> bool:
    return not opt_out_requested and LeadStatus(status) not in {
        LeadStatus.HANDED_OVER,
        LeadStatus.BOOKED,
        LeadStatus.CLOSED,
        LeadStatus.OPTED_OUT,
    }
