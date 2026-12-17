from datetime import datetime, timezone

from app.capture.schemas import InstagramPayload, WebsitePayload
from app.domain.enums import LeadSource
from app.repositories.supporting import WebhookEventRepository


class CaptureReceipt:
    def __init__(self, event_id, source):
        self.event_id = event_id
        self.source = source
        self.status = "received"


class CaptureService:
    def __init__(self, webhook_repository: WebhookEventRepository):
        self.webhooks = webhook_repository

    def capture_instagram(self, payload: InstagramPayload) -> CaptureReceipt:
        return self._capture(LeadSource.INSTAGRAM, payload.external_event_id, payload)

    def capture_website(self, payload: WebsitePayload) -> CaptureReceipt:
        return self._capture(LeadSource.WEBSITE, payload.external_submission_id, payload)

    def _capture(self, source: LeadSource, external_id: str | None, payload) -> CaptureReceipt:
        event = self.webhooks.add(
            source.value, external_id, payload=payload.model_dump(mode="json")
        )
        event.received_at = datetime.now(timezone.utc)
        event.processing_status = "RECEIVED"
        return CaptureReceipt(event.id, source.value.lower())
