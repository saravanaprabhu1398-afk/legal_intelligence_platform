"""The bitemporal provision-version model (ARCHITECTURE.md §5.2; rules 4 and 8).

All data here is synthetic. Real-law temporal regression cases (e.g. Minimum Wages Act -> Code on
Wages) belong in this directory too, once their fixtures and effective dates are legally verified.
"""

import hashlib
import uuid
from datetime import UTC, date, datetime

import pytest
from sqlalchemy.dialects.postgresql import Range
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from lip.corpus.models import (
    LegalWork,
    Provision,
    ProvisionVersion,
    SourceRegistry,
    SourceSnapshot,
)
from lip.corpus.temporal import version_as_of, version_history

T0 = datetime(2026, 1, 1, tzinfo=UTC)
T1 = datetime(2026, 6, 1, tzinfo=UTC)


@pytest.fixture
def provision(session: Session) -> Provision:
    session.add(
        SourceRegistry(
            source_id="test-source",
            name="Synthetic source",
            base_url="https://example.invalid",
            access_method="fixture",
            permission_status="cleared",
        )
    )
    session.add(
        LegalWork(
            work_id="in-tn/act/2000/test-1",
            work_type="act",
            jurisdiction="IN-TN",
            title="Synthetic Test Act, 2000",
            issuer="Test Legislature",
            year=2000,
            status="in_force",
        )
    )
    session.flush()
    prov = Provision(work_id="in-tn/act/2000/test-1", eid="sec_5", kind="section", ordinal=5)
    session.add(prov)
    session.flush()
    return prov


def _snapshot(session: Session, body: str) -> SourceSnapshot:
    snap = SourceSnapshot(
        source_id="test-source",
        url=f"https://example.invalid/{uuid.uuid4()}",
        retrieved_at=T0,
        sha256=hashlib.sha256(body.encode()).hexdigest(),
        object_uri=f"s3://fixtures/{uuid.uuid4()}",
        media_type="text/html",
    )
    session.add(snap)
    session.flush()
    return snap


def _version(
    session: Session,
    provision: Provision,
    body: str,
    valid: tuple[date | None, date | None],
    recorded: tuple[datetime, datetime | None] = (T0, None),
    language: str = "en",
) -> ProvisionVersion:
    v = ProvisionVersion(
        provision_id=provision.id,
        language=language,
        body=body,
        valid_period=Range(valid[0], valid[1], bounds="[)"),
        recorded_period=Range(recorded[0], recorded[1], bounds="[)"),
        status="in_force",
        source_snapshot_id=_snapshot(session, body).id,
        text_sha256=hashlib.sha256(body.encode()).hexdigest(),
    )
    session.add(v)
    session.flush()
    return v


def test_as_of_picks_the_version_in_force(session: Session, provision: Provision) -> None:
    old = _version(session, provision, "original text", (date(2001, 4, 1), date(2025, 11, 21)))
    new = _version(session, provision, "substituted text", (date(2025, 11, 21), None))

    assert version_as_of(session, provision.id, date(2025, 6, 1)) == old
    assert version_as_of(session, provision.id, date(2025, 11, 20)) == old
    assert version_as_of(session, provision.id, date(2025, 11, 21)) == new  # half-open boundary
    assert version_as_of(session, provision.id, date(2030, 1, 1)) == new
    assert version_as_of(session, provision.id, date(2001, 3, 31)) is None  # before enactment
    assert version_history(session, provision.id) == [old, new]


def test_database_rejects_two_versions_valid_on_the_same_day(
    session: Session, provision: Provision
) -> None:
    _version(session, provision, "first", (date(2001, 4, 1), None))
    with pytest.raises(IntegrityError, match="ex_one_version_per_day"), session.begin_nested():
        _version(session, provision, "overlapping", (date(2020, 1, 1), None))


def test_languages_are_versioned_independently(session: Session, provision: Provision) -> None:
    en = _version(session, provision, "english text", (date(2001, 4, 1), None))
    ta = _version(session, provision, "tamil text", (date(2001, 4, 1), None), language="ta")

    assert version_as_of(session, provision.id, date(2010, 1, 1)) == en
    assert version_as_of(session, provision.id, date(2010, 1, 1), language="ta") == ta


def test_correction_preserves_what_was_believed_before(
    session: Session, provision: Provision
) -> None:
    """A correction closes the old belief and records a new one; past answers stay reproducible."""
    wrong = _version(session, provision, "mis-transcribed", (date(2001, 4, 1), None), (T0, T1))
    fixed = _version(session, provision, "corrected", (date(2001, 4, 1), None), (T1, None))

    as_of = date(2010, 1, 1)
    assert version_as_of(session, provision.id, as_of) == fixed
    assert version_as_of(
        session, provision.id, as_of, known_at=datetime(2026, 3, 1, tzinfo=UTC)
    ) == (wrong)


def test_version_must_have_a_start_date(session: Session, provision: Provision) -> None:
    with pytest.raises(IntegrityError, match="ck_version_valid_from"), session.begin_nested():
        _version(session, provision, "no start", (None, date(2020, 1, 1)))
