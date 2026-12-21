"""As-of resolution over bitemporal provision versions (ARCHITECTURE.md §5.2, rule 4)."""

from datetime import date, datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import ColumnElement

from lip.corpus.models import ProvisionVersion


def _known_at(known_at: datetime | None) -> ColumnElement[bool]:
    """Current beliefs if ``known_at`` is None, else what the corpus believed at that instant."""
    if known_at is None:
        return func.upper_inf(ProvisionVersion.recorded_period)
    return ProvisionVersion.recorded_period.contains(known_at)


def version_as_of(
    session: Session,
    provision_id: UUID,
    as_of: date,
    *,
    language: str = "en",
    known_at: datetime | None = None,
) -> ProvisionVersion | None:
    """The version of ``provision_id`` in force on ``as_of``, as the corpus knew it at ``known_at``.

    Returns None when no version applies on that date (not yet enacted, or no text recorded).
    A repealed or omitted provision returns its version with that status. Callers must surface the
    status instead of treating the text as live law.
    """
    stmt = select(ProvisionVersion).where(
        ProvisionVersion.provision_id == provision_id,
        ProvisionVersion.language == language,
        ProvisionVersion.valid_period.contains(as_of),
        _known_at(known_at),
    )
    return session.scalars(stmt).one_or_none()


def version_history(
    session: Session, provision_id: UUID, *, language: str = "en", known_at: datetime | None = None
) -> list[ProvisionVersion]:
    """All versions of a provision on the valid-time axis, oldest first."""
    stmt = (
        select(ProvisionVersion)
        .where(
            ProvisionVersion.provision_id == provision_id,
            ProvisionVersion.language == language,
            _known_at(known_at),
        )
        .order_by(func.lower(ProvisionVersion.valid_period))
    )
    return list(session.scalars(stmt))
