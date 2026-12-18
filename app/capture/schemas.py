from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class CapturePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    message: str = Field(min_length=1, max_length=10000)
    timestamp: datetime | None = None

    @field_validator("message")
    @classmethod
    def meaningful_message(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("message must contain non-whitespace text")
        return value.strip()


class InstagramPayload(CapturePayload):
    external_event_id: str | None = Field(default=None, max_length=255)
    sender_id: str = Field(min_length=1, max_length=255)
    instagram_username: str | None = Field(default=None, max_length=255)
    sender_name: str | None = Field(default=None, max_length=255)
    email: str | None = Field(default=None, max_length=320)
    phone: str | None = Field(default=None, max_length=64)
    company: str | None = Field(default=None, max_length=255)
    location: str | None = Field(default=None, max_length=255)


class WebsitePayload(CapturePayload):
    external_submission_id: str | None = Field(default=None, max_length=255)
    name: str | None = Field(default=None, max_length=255)
    email: str | None = Field(default=None, max_length=320)
    phone: str | None = Field(default=None, max_length=64)
    company: str | None = Field(default=None, max_length=255)
    location: str | None = Field(default=None, max_length=255)
    service_interest: str | None = Field(default=None, max_length=255)

    @model_validator(mode="after")
    def has_inquiry(self):
        if not self.message.strip():
            raise ValueError("inquiry details are required")
        return self
