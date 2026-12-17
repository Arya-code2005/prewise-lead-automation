from datetime import datetime, timezone
from uuid import uuid4

from app.adapters.llm.clients import FakeLLMClient
from app.adapters.llm.factory import create_llm_client
from app.domain.enums import LeadSource
from app.domain.models import NormalizedLead
from app.services.qualification_extraction import QualificationExtractionService


def lead(message="Need a website, budget about 1200 USD. 你好"):
    return NormalizedLead(lead_id=uuid4(), source=LeadSource.WEBSITE,
        received_at=datetime.now(timezone.utc), message=message)


def test_fake_extraction_validates_decimal_and_metadata():
    client = FakeLLMClient({"need": "website", "budget_amount": "1200.00", "currency": "USD"})
    result = QualificationExtractionService(client).extract(lead())
    assert result.success and result.qualification.budget_amount == 1200
    assert result.qualification.currency == "USD"
    assert result.prompt_version == "v1" and result.model_id == "fake"


def test_invalid_output_repair_and_exhaustion():
    class SequenceClient(FakeLLMClient):
        def __init__(self, values):
            super().__init__()
            self.values = iter(values)
            self.calls = 0
        def extract(self, prompt_version, prompt, payload):
            self.calls += 1
            return next(self.values)

    client = SequenceClient([{"score": "HOT"}, {"urgency": "UNKNOWN"}])
    assert QualificationExtractionService(client, max_attempts=2).extract(lead()).success
    assert client.calls == 2
    failed = QualificationExtractionService(
        SequenceClient([{"route": "FOLLOW_UP"}] * 2), max_attempts=2
    ).extract(lead())
    assert not failed.success and failed.qualification is None


def test_provider_factory_defaults_to_offline_fake():
    assert isinstance(create_llm_client("fake"), FakeLLMClient)
