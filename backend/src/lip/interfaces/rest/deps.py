"""FastAPI dependencies shared by REST routes."""

from collections.abc import Iterator

from sqlalchemy.orm import Session

from lip.platform.db import unit_of_work


def db_session() -> Iterator[Session]:
    """One unit of work per request.

    Phase 4 replaces ``None`` with the tenant derived from the validated credential (rule 2).
    """
    with unit_of_work(tenant_id=None) as session:
        yield session
