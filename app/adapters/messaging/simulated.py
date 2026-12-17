"""Local-only idempotent messaging client; it never contacts a real channel."""

import hashlib
import threading
from datetime import datetime, timezone
from typing import Callable
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field

from app.domain.enums import ActionStatus, RouteType
from app.domain.models import ActionResult


class ValidatedMessage(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    content: str = Field(min_length=1, max_length=5000)
    recipient: str = Field(min_length=1, max_length=512)


class SimulatedMessagingClient:
    """Return deterministic local delivery outcomes compatible with MessagingClient."""

    def __init__(
        self,
        lead_id: UUID,
        failure_mode: bool | Callable[[str, str], bool] = False,
        action_type: RouteType = RouteType.FOLLOW_UP,
    ):
        self.lead_id = lead_id
        self.failure_mode = failure_mode
        self.action_type = action_type
        self._results: dict[str, ActionResult] = {}
        self._lock = threading.Lock()
        self.delivery_count = 0

    def send(self, message: str, recipient: str, idempotency_key: str) -> ActionResult:
        validated = ValidatedMessage(content=message, recipient=recipient)
        if not idempotency_key.strip():
            raise ValueError("idempotency_key is required")
        with self._lock:
            previous = self._results.get(idempotency_key)
            if previous is not None:
                return previous
            failed = (
                self.failure_mode(validated.content, validated.recipient)
                if callable(self.failure_mode)
                else self.failure_mode
            )
            self.delivery_count += 1
            digest = hashlib.sha256(idempotency_key.encode("utf-8")).hexdigest()[:24]
            result = ActionResult(
                action_id=uuid4(),
                lead_id=self.lead_id,
                action_type=self.action_type,
                status=ActionStatus.FAILED if failed else ActionStatus.SUCCESS,
                idempotency_key=idempotency_key,
                message=validated.content,
                external_reference=None if failed else f"sim-msg-{digest}",
                error="simulated delivery failure" if failed else None,
                created_at=datetime.now(timezone.utc),
            )
            self._results[idempotency_key] = result
            return result
