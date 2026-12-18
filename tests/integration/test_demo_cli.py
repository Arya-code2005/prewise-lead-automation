import json
import subprocess
import sys

from sqlalchemy import select

from app.repositories.database import build_engine, create_session_factory
from app.repositories.models import LeadRecord, OutboundAction


def test_offline_demo_persists_routes_replay_recovery_and_explicit_booking(tmp_path):
    command = [sys.executable, "-m", "scripts.demo"]
    completed = subprocess.run(
        [*command, "--scenario", "all", "--output-dir", str(tmp_path)],
        check=True, capture_output=True, text=True,
    )
    summary = json.loads(completed.stdout)
    cases = {case["scenario"]: case for case in summary["results"]}
    assert set(cases) == {"hot", "warm", "cold", "adversarial", "optout", "recovery"}
    assert all(case["replay_created_actions"] == 0 for case in cases.values())
    assert cases["hot"]["crm"]["classification"] == "HOT"
    assert cases["warm"]["crm"]["classification"] == "WARM"
    assert cases["cold"]["crm"]["classification"] == "COLD"
    assert cases["hot"]["crm"]["status"] == "SCORED"
    assert cases["cold"]["crm"]["actions"] == []
    assert cases["adversarial"]["extraction_calls"] == 0
    assert cases["adversarial"]["crm"]["status"] == "HANDED_OVER"
    assert cases["optout"]["extraction_calls"] == 0
    assert cases["optout"]["crm"]["status"] == "OPTED_OUT"
    assert cases["recovery"]["recovery"]["outcome"] == "RETRIED_SUCCESS"
    assert len(cases["recovery"]["crm"]["actions"]) == 1
    assert cases["recovery"]["crm"]["errors"][0]["status"] == "RESOLVED"

    hot = cases["hot"]["crm"]
    offered = json.loads(hot["actions"][0]["message"])["offered_slots"]
    booking_command = [
        *command, "--database-url", summary["database_url"], "--lead-id", hot["lead_id"],
        "--select-slot", offered[0],
    ]
    booking = subprocess.run(booking_command, check=True, capture_output=True, text=True)
    assert json.loads(booking.stdout.splitlines()[0])["booking_outcome"] == "BOOKED"
    subprocess.run(booking_command, check=True, capture_output=True, text=True)
    engine = build_engine(summary["database_url"])
    try:
        factory = create_session_factory(engine)
        with factory() as session:
            assert session.get(LeadRecord, hot["lead_id"]).status == "BOOKED"
            actions = session.scalars(
                select(OutboundAction).where(OutboundAction.lead_id == hot["lead_id"])
            ).all()
            assert len(actions) == 3
            assert all(action.status == "SUCCESS" for action in actions)
    finally:
        engine.dispose()
