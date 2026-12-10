"""SignalDesk test fixtures: temp SQLite, no network, no API key.

Overrides the template's session-scoped `db`/`client` fixtures (which
assume a Postgres DATABASE_URL) for everything under tests/signaldesk/.
"""

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.engine import Engine
from sqlmodel import Session, SQLModel, create_engine

import app.models  # noqa: F401  registers all tables


@pytest.fixture(scope="function")
def engine(tmp_path) -> Engine:
    db_file = tmp_path / "signaldesk-test.db"
    eng = create_engine(
        f"sqlite:///{db_file}", connect_args={"check_same_thread": False}
    )
    SQLModel.metadata.create_all(eng)
    yield eng
    eng.dispose()


@pytest.fixture(scope="function")
def db(engine: Engine) -> Generator[Session]:
    # Shadows tests/conftest.py `db` for this package (nearer conftest wins).
    with Session(engine) as session:
        yield session


@pytest.fixture(scope="function")
def client(engine: Engine) -> Generator[TestClient]:
    from app.api.deps import get_db
    from app.api.routes.signaldesk import get_signaldesk_session
    from app.main import app

    def _session() -> Generator[Session]:
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_db] = _session
    app.dependency_overrides[get_signaldesk_session] = _session
    try:
        with TestClient(app) as c:
            yield c
    finally:
        app.dependency_overrides.pop(get_db, None)
        app.dependency_overrides.pop(get_signaldesk_session, None)
