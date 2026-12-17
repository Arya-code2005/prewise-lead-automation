from enum import StrEnum


class LeadSource(StrEnum):
    INSTAGRAM = "INSTAGRAM"
    WEBSITE = "WEBSITE"


class LeadStatus(StrEnum):
    NEW = "NEW"
    QUALIFYING = "QUALIFYING"
    AWAITING_CLARIFICATION = "AWAITING_CLARIFICATION"
    SCORED = "SCORED"
    FOLLOW_UP_SENT = "FOLLOW_UP_SENT"
    BOOKED = "BOOKED"
    HANDED_OVER = "HANDED_OVER"
    CLOSED = "CLOSED"
    OPTED_OUT = "OPTED_OUT"


class LeadScore(StrEnum):
    HOT = "HOT"
    WARM = "WARM"
    COLD = "COLD"


class RouteType(StrEnum):
    BOOK_CONSULTATION = "BOOK_CONSULTATION"
    FOLLOW_UP = "FOLLOW_UP"
    NURTURE = "NURTURE"
    PARK = "PARK"
    HUMAN_REVIEW = "HUMAN_REVIEW"
    NO_ACTION = "NO_ACTION"


class Urgency(StrEnum):
    IMMEDIATE = "IMMEDIATE"
    SHORT_TERM = "SHORT_TERM"
    LONG_TERM = "LONG_TERM"
    UNKNOWN = "UNKNOWN"


class SensitiveCategory(StrEnum):
    COMPLAINT = "COMPLAINT"
    LEGAL_THREAT = "LEGAL_THREAT"
    ABUSE = "ABUSE"
    HUMAN_REQUEST = "HUMAN_REQUEST"
    NONE = "NONE"


class ActionStatus(StrEnum):
    PENDING = "PENDING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    SKIPPED = "SKIPPED"
