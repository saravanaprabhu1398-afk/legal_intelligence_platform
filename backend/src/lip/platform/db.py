"""Database engine, sessions and tenant context.

Tenant isolation (ARCHITECTURE.md §8, rule 2): every unit of work that touches tenant data runs in a
transaction whose ``app.tenant_id`` setting is taken from the validated credential. Postgres
row-level security policies read that setting. Never set it from request input.

Services receive a ``Session`` from their caller (an interface or a job) and never open their own.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from functools import lru_cache
from typing import cast
from uuid import UUID

from sqlalchemy import Connection, Engine, create_engine, event, text
from sqlalchemy.orm import DeclarativeBase, Session, SessionTransaction, sessionmaker

from lip.platform.settings import get_settings

_TENANT_KEY = "lip.tenant_id"


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""


@lru_cache
def get_engine(url: str | None = None) -> Engine:
    return create_engine(url or get_settings().database_url, pool_pre_ping=True)


def session_factory(engine: Engine | None = None) -> sessionmaker[Session]:
    return sessionmaker(bind=engine or get_engine(), expire_on_commit=False)


@event.listens_for(Session, "after_begin")
def _apply_tenant_context(session: Session, _: SessionTransaction, connection: Connection) -> None:
    """Set ``app.tenant_id`` at the start of every transaction of a unit-of-work session.

    Lazy on purpose: a session that never queries never connects.
    """
    if _TENANT_KEY in session.info:
        tenant_id: UUID | None = session.info[_TENANT_KEY]
        connection.execute(
            text("SELECT set_config('app.tenant_id', :tenant_id, true)"),
            {"tenant_id": str(tenant_id) if tenant_id else ""},
        )


@contextmanager
def unit_of_work(tenant_id: UUID | None, engine: Engine | None = None) -> Iterator[Session]:
    """A session scoped to ``tenant_id``. Commits on success, rolls back on error.

    ``tenant_id=None`` means public-corpus access only: RLS policies (Phase 4) then expose no
    tenant-owned rows. Interfaces pass the tenant from the validated credential, never from input.
    """
    session = session_factory(engine)()
    session.info[_TENANT_KEY] = tenant_id
    try:
        yield session
        session.commit()
    except BaseException:
        session.rollback()
        raise
    finally:
        session.close()


def current_tenant(session: Session) -> UUID | None:
    """The tenant this session is scoped to (for audit records and cache keys)."""
    return cast(UUID | None, session.info.get(_TENANT_KEY))
