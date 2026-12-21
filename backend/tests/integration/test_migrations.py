"""The ORM models and the Alembic migrations describe the same schema."""

from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import Engine

import lip.corpus.models  # noqa: F401  (registers tables)
from lip.platform.db import Base


def test_models_match_migrations(engine: Engine) -> None:
    with engine.connect() as conn:
        diff = compare_metadata(MigrationContext.configure(conn), Base.metadata)
    assert diff == [], (
        "Models and migrations disagree. Generate a migration:\n"
        "  uv run alembic revision --autogenerate -m '<what changed>'\n"
        f"Differences: {diff}"
    )
