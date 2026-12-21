"""ORM models for the canonical legal corpus (ARCHITECTURE.md §5).

The schema itself is owned by Alembic (``migrations/``). Keep these models and the migrations in
step; ``tests/integration/test_migrations.py`` checks that they agree.

Two timelines on every provision version (bitemporal):
* ``valid_period`` (daterange, half-open ``[from, to)``): when the law applies. Drives ``as_of``.
* ``recorded_period`` (tstzrange): when the corpus held this belief. Corrections close the old row
  and insert a new one. Rows are never updated in place, which makes past answers reproducible.
"""

import uuid
from datetime import date, datetime
from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Computed,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import DATERANGE, TSTZRANGE, TSVECTOR, ExcludeConstraint
from sqlalchemy.orm import Mapped, mapped_column

from lip.platform.db import Base

JURISDICTION_PATTERN = "^IN(-[A-Z]{2})?$"  # ISO 3166-2: IN = Union of India, IN-TN = Tamil Nadu


class SourceRegistry(Base):
    """Official sources and whether we are permitted to ingest them (rule 5)."""

    __tablename__ = "source_registry"
    __table_args__ = (
        CheckConstraint(
            "permission_status IN ('cleared', 'pending', 'denied')", name="ck_source_permission"
        ),
    )

    source_id: Mapped[str] = mapped_column(Text, primary_key=True)
    name: Mapped[str] = mapped_column(Text)
    base_url: Mapped[str] = mapped_column(Text)
    access_method: Mapped[str] = mapped_column(Text)
    permission_status: Mapped[str] = mapped_column(Text, server_default="pending")
    refresh_cadence: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)


class SourceSnapshot(Base):
    """An immutable, content-addressed copy of one fetched source document."""

    __tablename__ = "source_snapshot"
    __table_args__ = (UniqueConstraint("source_id", "sha256", name="uq_snapshot_content"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=func.gen_random_uuid())
    source_id: Mapped[str] = mapped_column(ForeignKey("source_registry.source_id"))
    url: Mapped[str] = mapped_column(Text)
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    sha256: Mapped[str] = mapped_column(Text)
    object_uri: Mapped[str] = mapped_column(Text)
    media_type: Mapped[str] = mapped_column(Text)
    parser_version: Mapped[str | None] = mapped_column(Text)


class LegalWork(Base):
    """The abstract legal instrument (FRBR "work"), e.g. an Act, a set of Rules, a notification."""

    __tablename__ = "legal_work"
    __table_args__ = (
        CheckConstraint(
            "work_type IN ('act', 'rule', 'regulation', 'notification', 'order')",
            name="ck_work_type",
        ),
        CheckConstraint(f"jurisdiction ~ '{JURISDICTION_PATTERN}'", name="ck_work_jurisdiction"),
        CheckConstraint(
            "status IN ('in_force', 'partially_in_force', 'not_in_force', 'repealed')",
            name="ck_work_status",
        ),
        Index(
            "ix_legal_work_title_trgm",
            "title",
            postgresql_using="gin",
            postgresql_ops={"title": "gin_trgm_ops"},
        ),
    )

    work_id: Mapped[str] = mapped_column(Text, primary_key=True)  # e.g. in-tn/act/1947/<no>
    work_type: Mapped[str] = mapped_column(Text)
    jurisdiction: Mapped[str] = mapped_column(Text)
    title: Mapped[str] = mapped_column(Text)
    short_title: Mapped[str | None] = mapped_column(Text)
    issuer: Mapped[str] = mapped_column(Text)
    number: Mapped[str | None] = mapped_column(Text)
    year: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(Text)
    canonical_url: Mapped[str | None] = mapped_column(Text)
    parent_work_id: Mapped[str | None] = mapped_column(ForeignKey("legal_work.work_id"))


class Provision(Base):
    """A stable structural unit of a work (section, clause...). Text lives in its versions."""

    __tablename__ = "provision"
    __table_args__ = (
        UniqueConstraint("work_id", "eid", name="uq_provision_eid"),
        CheckConstraint(
            "kind IN ('preamble', 'part', 'chapter', 'section', 'subsection', 'clause', "
            "'subclause', 'proviso', 'explanation', 'schedule', 'paragraph')",
            name="ck_provision_kind",
        ),
        Index("ix_provision_parent", "parent_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=func.gen_random_uuid())
    work_id: Mapped[str] = mapped_column(ForeignKey("legal_work.work_id"))
    eid: Mapped[str] = mapped_column(Text)  # Akoma Ntoso-style path, e.g. sec_5__subsec_1__cl_a
    kind: Mapped[str] = mapped_column(Text)
    parent_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("provision.id"))
    ordinal: Mapped[int] = mapped_column(Integer)
    heading: Mapped[str | None] = mapped_column(Text)


class AmendmentEvent(Base):
    """A legal change (insert, substitute, omit, repeal, commence), pending or reviewed."""

    __tablename__ = "amendment_event"
    __table_args__ = (
        CheckConstraint(
            "action IN ('insert', 'substitute', 'omit', 'repeal', 'commence')",
            name="ck_amendment_action",
        ),
        CheckConstraint(
            "review_status IN ('pending', 'approved', 'rejected')", name="ck_amendment_review"
        ),
        CheckConstraint(
            "review_status = 'pending' OR (reviewer IS NOT NULL AND reviewed_at IS NOT NULL)",
            name="ck_amendment_reviewed_by",
        ),
        Index("ix_amendment_effective_on", "effective_on"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=func.gen_random_uuid())
    amending_work_id: Mapped[str] = mapped_column(ForeignKey("legal_work.work_id"))
    action: Mapped[str] = mapped_column(Text)
    notified_on: Mapped[date | None] = mapped_column(Date)
    effective_on: Mapped[date] = mapped_column(Date)
    source_snapshot_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("source_snapshot.id"))
    review_status: Mapped[str] = mapped_column(Text, server_default="pending")
    reviewer: Mapped[str | None] = mapped_column(Text)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    notes: Mapped[str | None] = mapped_column(Text)


class ProvisionVersion(Base):
    """The text of a provision in one language, valid for a date range (FRBR "expression")."""

    __tablename__ = "provision_version"
    __table_args__ = (
        CheckConstraint("language IN ('en', 'ta', 'hi')", name="ck_version_language"),
        CheckConstraint(
            "status IN ('in_force', 'not_commenced', 'omitted', 'repealed')",
            name="ck_version_status",
        ),
        CheckConstraint(
            "NOT isempty(valid_period) AND NOT lower_inf(valid_period)",
            name="ck_version_valid_from",
        ),
        CheckConstraint(
            "NOT isempty(recorded_period) AND NOT lower_inf(recorded_period)",
            name="ck_version_recorded_from",
        ),
        # Rule 4 enforced by the database: among current beliefs, at most one version of a
        # provision per language is valid on any given day.
        ExcludeConstraint(
            ("provision_id", "="),
            ("language", "="),
            ("valid_period", "&&"),
            name="ex_one_version_per_day",
            using="gist",
            where=text("upper_inf(recorded_period)"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=func.gen_random_uuid())
    provision_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("provision.id"))
    language: Mapped[str] = mapped_column(Text, server_default="en")
    authoritative: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))
    body: Mapped[str] = mapped_column(Text)
    valid_period: Mapped[Any] = mapped_column(DATERANGE)
    recorded_period: Mapped[Any] = mapped_column(
        TSTZRANGE, server_default=text("tstzrange(now(), NULL, '[)')")
    )
    status: Mapped[str] = mapped_column(Text)
    amendment_event_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("amendment_event.id"))
    source_snapshot_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("source_snapshot.id"))
    text_sha256: Mapped[str] = mapped_column(Text)


class Judgment(Base):
    """A court decision. Pilot courts: Supreme Court of India (SCI), Madras High Court (MHC)."""

    __tablename__ = "judgment"
    __table_args__ = (CheckConstraint("court IN ('SCI', 'MHC')", name="ck_judgment_court"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=func.gen_random_uuid())
    court: Mapped[str] = mapped_column(Text)
    bench: Mapped[str | None] = mapped_column(Text)
    case_number: Mapped[str] = mapped_column(Text)
    neutral_citation: Mapped[str | None] = mapped_column(Text, unique=True)
    title: Mapped[str] = mapped_column(Text)
    decided_on: Mapped[date] = mapped_column(Date)
    source_snapshot_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("source_snapshot.id"))


class JudgmentProvision(Base):
    """A judgment interprets or applies a provision."""

    __tablename__ = "judgment_provision"

    judgment_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("judgment.id"), primary_key=True)
    provision_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("provision.id"), primary_key=True)


class Passage(Base):
    """A retrieval unit derived from a provision version or a judgment paragraph (§5.3).

    Derived data: always rebuildable from versions and judgments.
    ``tenant_id`` NULL = public corpus. Tenant-private passages (deferred) will be protected by
    row-level security (Phase 4).
    """

    __tablename__ = "passage"
    __table_args__ = (
        CheckConstraint(
            "(provision_version_id IS NULL) <> (judgment_id IS NULL)", name="ck_passage_origin"
        ),
        CheckConstraint(f"jurisdiction ~ '{JURISDICTION_PATTERN}'", name="ck_passage_jurisdiction"),
        Index("ix_passage_tsv", "tsv", postgresql_using="gin"),
        Index("ix_passage_valid_period", "valid_period", postgresql_using="gist"),
        Index("ix_passage_jurisdiction", "jurisdiction"),
        Index("ix_passage_provision_version", "provision_version_id"),
        Index("ix_passage_judgment", "judgment_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=func.gen_random_uuid())
    provision_version_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("provision_version.id")
    )
    judgment_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("judgment.id"))
    paragraph_no: Mapped[int | None] = mapped_column(Integer)
    tenant_id: Mapped[uuid.UUID | None] = mapped_column()
    text: Mapped[str] = mapped_column(Text)
    tsv: Mapped[Any] = mapped_column(
        TSVECTOR, Computed("to_tsvector('english', text)", persisted=True)
    )
    # Dimension is fixed after the embedding bake-off (ARCHITECTURE.md §11.2, decision D6).
    embedding: Mapped[Any | None] = mapped_column(Vector())
    embedding_model: Mapped[str | None] = mapped_column(Text)
    valid_period: Mapped[Any] = mapped_column(DATERANGE)
    jurisdiction: Mapped[str] = mapped_column(Text)
    work_type: Mapped[str | None] = mapped_column(Text)
