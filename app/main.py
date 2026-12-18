from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.capture.resolution import IdentityResolutionService
from app.capture.schemas import InstagramPayload, WebsitePayload
from app.capture.service import CaptureService
from app.config import load_project_env
from app.demo_ui import initialize_demo_database
from app.demo_ui import router as demo_router
from app.repositories.database import build_engine, create_session_factory, initialize_database
from app.repositories.supporting import WebhookEventRepository


def _build_configured_engine():
    load_project_env()
    return build_engine()


engine = _build_configured_engine()
SessionFactory = create_session_factory(engine)


@asynccontextmanager
async def lifespan(_app):
    initialize_database(engine)
    initialize_demo_database()
    yield


app = FastAPI(title="Prewise Lead Automation", lifespan=lifespan)
app.include_router(demo_router)


def get_session():
    session = SessionFactory()
    try:
        yield session
    finally:
        session.close()


def get_capture_service(session: Session = Depends(get_session)) -> CaptureService:
    return CaptureService(WebhookEventRepository(session))


@app.get("/")
def root() -> dict[str, str]:
    return {"service": "prewise-lead-automation", "status": "ready"}


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "healthy", "service": "prewise-lead-automation"}


@app.post("/api/v1/webhooks/instagram", status_code=202)
def capture_instagram(
    payload: InstagramPayload, service: CaptureService = Depends(get_capture_service)
):
    try:
        receipt = service.capture_instagram(payload)
        service.webhooks.session.commit()
        resolution = IdentityResolutionService(service.webhooks.session).resolve_event(
            __import__("uuid").UUID(receipt.event_id)
        )
        service.webhooks.session.commit()
        return {
            "event_id": receipt.event_id,
            "source": receipt.source,
            "status": receipt.status,
            "lead_id": str(resolution.lead_id) if resolution.lead_id else None,
            "resolution": resolution.outcome.value,
        }
    except IntegrityError as exc:
        service.webhooks.session.rollback()
        raise HTTPException(status_code=409, detail="Event already received") from exc
    except SQLAlchemyError as exc:
        service.webhooks.session.rollback()
        raise HTTPException(status_code=503, detail="Capture persistence unavailable") from exc


@app.post("/api/v1/webhooks/website", status_code=202)
def capture_website(
    payload: WebsitePayload, service: CaptureService = Depends(get_capture_service)
):
    try:
        receipt = service.capture_website(payload)
        service.webhooks.session.commit()
        resolution = IdentityResolutionService(service.webhooks.session).resolve_event(
            __import__("uuid").UUID(receipt.event_id)
        )
        service.webhooks.session.commit()
        return {
            "event_id": receipt.event_id,
            "source": receipt.source,
            "status": receipt.status,
            "lead_id": str(resolution.lead_id) if resolution.lead_id else None,
            "resolution": resolution.outcome.value,
        }
    except IntegrityError as exc:
        service.webhooks.session.rollback()
        raise HTTPException(status_code=409, detail="Event already received") from exc
    except SQLAlchemyError as exc:
        service.webhooks.session.rollback()
        raise HTTPException(status_code=503, detail="Capture persistence unavailable") from exc
