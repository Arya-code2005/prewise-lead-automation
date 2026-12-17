import os
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.repositories.models import Base


def build_engine(database_url: str | None = None) -> Engine:
    url = database_url or os.getenv("DATABASE_URL", "sqlite:///./data/leads.db")
    if url.startswith("sqlite:///") and ":memory:" not in url:
        db_path = Path(url.removeprefix("sqlite:///"))
        if not db_path.is_absolute():
            db_path = Path.cwd() / db_path
        db_path.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(
        url, connect_args={"check_same_thread": False} if url.startswith("sqlite") else {}
    )
    if url.startswith("sqlite"):

        @event.listens_for(engine, "connect")
        def enable_foreign_keys(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return engine


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, expire_on_commit=False)


def initialize_database(engine: Engine) -> None:
    Base.metadata.create_all(engine)
    migrations = {
        "webhook_events": {
            "payload_json": "JSON NOT NULL DEFAULT '{}'",
            "processing_started_at": "DATETIME",
        },
        "error_queue": {
            "action_id": "VARCHAR(36)",
            "recovery_metadata": "JSON",
        },
        "audit_logs": {"metadata_json": "JSON"},
    }
    inspector = inspect(engine)
    table_names = set(inspector.get_table_names())
    for table, definitions in migrations.items():
        if table not in table_names:
            continue
        existing = {column["name"] for column in inspector.get_columns(table)}
        missing = {name: spec for name, spec in definitions.items() if name not in existing}
        if missing:
            with engine.begin() as connection:
                for name, spec in missing.items():
                    connection.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {spec}"))


@contextmanager
def session_scope(factory: sessionmaker[Session]) -> Iterator[Session]:
    session = factory()
    try:
        with session.begin():
            yield session
    finally:
        session.close()
