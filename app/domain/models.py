from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.domain.enums import (
    ActionStatus,
    LeadScore,
    LeadSource,
    RouteType,
    SensitiveCategory,
    Urgency,
)


class DomainModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Contact(DomainModel):
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    instagram_handle: str | None = None


class NormalizedLead(DomainModel):
    lead_id: UUID
    source: LeadSource
    source_event_id: str | None = None
    received_at: datetime
    contact: Contact = Field(default_factory=Contact)
    message: str
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("received_at")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("received_at must be timezone-aware")
        return value

    @field_validator("message")
    @classmethod
    def require_nonempty_message(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("message must not be empty")
        return value


class Evidence(DomainModel):
    field_name: str = Field(min_length=1)
    source_text: str = Field(min_length=1)


class Qualification(DomainModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    need: str | None = None
    service_category: str | None = None
    budget_text: str | None = None
    budget_amount: Decimal | None = None
    currency: str | None = None
    timeline: str | None = None
    urgency: Urgency = Urgency.UNKNOWN
    decision_maker: bool | None = None
    company: str | None = None
    company_size: str | None = None
    location: str | None = None
    language: str | None = None
    evidence: list[Evidence] = Field(default_factory=list)
    missing_critical_fields: list[str] = Field(default_factory=list)
    uncertainty_flags: list[str] = Field(default_factory=list)
    injection_suspected: bool = False
    sensitive_category: SensitiveCategory = SensitiveCategory.NONE
    opt_out_requested: bool = False
    consultation_requested: bool = False

    @field_validator("budget_amount")
    @classmethod
    def require_nonnegative_budget(cls, value: Decimal | None) -> Decimal | None:
        if value is not None and value < 0:
            raise ValueError("budget_amount cannot be negative")
        return value


class ScoreResult(DomainModel):
    score: LeadScore
    numeric_score: int = Field(ge=0, le=10)
    reason: str = Field(min_length=1)
    confidence: float = Field(ge=0, le=1)
    signals: list[str] = Field(default_factory=list)
    rubric_version: str = Field(min_length=1)


class RoutingDecision(DomainModel):
    lead_id: UUID
    route: RouteType
    reason: str = Field(min_length=1)
    requires_human_review: bool


class ActionResult(DomainModel):
    action_id: UUID
    lead_id: UUID
    action_type: RouteType
    status: ActionStatus
    idempotency_key: str = Field(min_length=1)
    message: str | None = None
    external_reference: str | None = None
    error: str | None = None
    created_at: datetime

    @field_validator("created_at")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("created_at must be timezone-aware")
        return value
