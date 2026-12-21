"""Shared fixtures.

Tests under ``integration/``, ``temporal/`` and ``isolation/`` are marked ``db``: they run against a
throwaway database created on the server in ``LIP_DATABASE_URL`` (default: local docker compose).
Start it with ``docker compose -f infra/docker-compose.yml up -d db`` from the repo root.
Run without a database: ``uv run pytest -m "not db"``. CI always runs the db tests.
"""

import uuid
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from lip.main import create_app
from lip.platform.settings import get_settings

BACKEND_DIR = Path(__file__).resolve().parents[1]
DB_DIRS = ("integration", "temporal", "isolation")


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    for item in items:
        if any(f"/tests/{d}/" in str(item.path) for d in DB_DIRS):
            item.add_marker(pytest.mark.db)


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(create_app(), base_url="http://localhost") as c:
        yield c


@pytest.fixture(scope="session")
def database_url() -> Iterator[str]:
    """A fresh database migrated to head, dropped after the session."""
    server_url = make_url(get_settings().database_url)
    test_db = f"lip_test_{uuid.uuid4().hex[:8]}"
    admin = create_engine(server_url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as conn:
            conn.execute(text(f'CREATE DATABASE "{test_db}"'))
    except OperationalError as exc:
        pytest.fail(
            f"PostgreSQL not reachable at {server_url.render_as_string(hide_password=True)}. "
            "Run: docker compose -f infra/docker-compose.yml up -d db  (or: pytest -m 'not db')\n"
            f"{exc}"
        )
    url = server_url.set(database=test_db).render_as_string(hide_password=False)
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.attributes["url"] = url
    command.upgrade(cfg, "head")
    try:
        yield url
    finally:
        with admin.connect() as conn:
            conn.execute(text(f'DROP DATABASE IF EXISTS "{test_db}" WITH (FORCE)'))
        admin.dispose()


@pytest.fixture(scope="session")
def engine(database_url: str) -> Iterator[Engine]:
    eng = create_engine(database_url)
    yield eng
    eng.dispose()


@pytest.fixture
def session(engine: Engine) -> Iterator[Session]:
    """A session inside a transaction that is rolled back after each test."""
    with engine.connect() as conn:
        trans = conn.begin()
        with Session(bind=conn, join_transaction_mode="create_savepoint") as s:
            yield s
        trans.rollback()
