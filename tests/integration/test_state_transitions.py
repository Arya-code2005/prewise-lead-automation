from datetime import datetime, timezone
from uuid import uuid4

import pytest

from app.domain.enums import LeadSource, LeadStatus
from app.domain.models import NormalizedLead
from app.repositories.database import (
    build_engine,
    create_session_factory,
    initialize_database,
    session_scope,
)
from app.repositories.lead_repository import SqlAlchemyLeadRepository
from app.repositories.models import LeadRecord
from app.services.lead_transition import LeadNotFoundError, LeadTransitionService


@pytest.fixture
def db(tmp_path):
    engine = build_engine(f"sqlite:///{tmp_path / 'state.sqlite'}")
    initialize_database(engine)
    factory = create_session_factory(engine)
    yield factory
    engine.dispose()


def make_lead():
    return NormalizedLead(
        lead_id=uuid4(),
        source=LeadSource.WEBSITE,
        received_at=datetime.now(timezone.utc),
        message="Need consultation",
    )


def test_transition_persists_and_duplicate_has_no_activity(db):
    lead = make_lead()
    with session_scope(db) as session:
        SqlAlchemyLeadRepository(session).create(lead)
    with session_scope(db) as session:
        svc = LeadTransitionService(session)
        assert svc.transition(lead.lead_id, LeadStatus.QUALIFYING, "begin", "system")
        assert not svc.transition(lead.lead_id, LeadStatus.QUALIFYING, "repeat", "system")
    with db() as session:
        row = session.get(LeadRecord, str(lead.lead_id))
        assert row.status == "QUALIFYING"
        assert len(SqlAlchemyLeadRepository(session).get_activity_history(lead.lead_id)) == 1


def test_transition_activity_failure_rolls_back_and_missing_lead(db):
    lead = make_lead()
    with session_scope(db) as session:
        SqlAlchemyLeadRepository(session).create(lead)
    with pytest.raises(Exception):
        with session_scope(db) as session:
            svc = LeadTransitionService(session)
            svc.transition(lead.lead_id, LeadStatus.QUALIFYING, "reason", "actor")
            raise RuntimeError("force transaction rollback")
    with db() as session:
        assert session.get(LeadRecord, str(lead.lead_id)).status == "NEW"
    with db() as session:
        with pytest.raises(LeadNotFoundError):
            LeadTransitionService(session).transition(uuid4(), LeadStatus.QUALIFYING, "x", "x")
