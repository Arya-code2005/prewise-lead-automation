from datetime import datetime
from typing import Any, Protocol
from uuid import UUID

from app.domain.models import ActionResult, Contact, NormalizedLead


class LeadRepository(Protocol):
    def get_by_id(self, lead_id: UUID) -> NormalizedLead | None: ...

    def find_by_contact(self, contact: Contact) -> list[NormalizedLead]: ...

    def create(self, lead: NormalizedLead) -> NormalizedLead: ...

    def update(self, lead: NormalizedLead) -> NormalizedLead: ...

    def record_activity(self, lead_id: UUID, activity: dict[str, Any]) -> None: ...


class LLMClient(Protocol):
    @property
    def model_id(self) -> str: ...

    def extract(
        self, prompt_version: str, prompt: str, payload: dict[str, Any]
    ) -> dict[str, Any]: ...

    @property
    def token_usage(self) -> dict[str, int] | None: ...

    @property
    def latency_ms(self) -> float | None: ...


class MessagingClient(Protocol):
    def send(self, message: str, recipient: str, idempotency_key: str) -> ActionResult: ...


class CalendarClient(Protocol):
    def available_slots(self, start: datetime, end: datetime) -> list[datetime]: ...

    def book(self, lead_id: UUID, slot: datetime, idempotency_key: str) -> ActionResult: ...
