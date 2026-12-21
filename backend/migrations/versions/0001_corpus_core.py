"""corpus core: works, provisions, bitemporal versions, snapshots, passages

See docs/ARCHITECTURE.md §5 and docs/adr/0002-legal-version-model.md.

Revision ID: 0001
Revises:
Create Date: 2026-12-21 11:59:07.290957
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


EXTENSIONS = ("btree_gist", "pg_trgm", "vector")  # exclusion constraint, trigram search, embeddings


def upgrade() -> None:
    for ext in EXTENSIONS:
        op.execute(f"CREATE EXTENSION IF NOT EXISTS {ext}")

    op.create_table(
        "legal_work",
        sa.Column("work_id", sa.Text(), nullable=False),
        sa.Column("work_type", sa.Text(), nullable=False),
        sa.Column("jurisdiction", sa.Text(), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("short_title", sa.Text(), nullable=True),
        sa.Column("issuer", sa.Text(), nullable=False),
        sa.Column("number", sa.Text(), nullable=True),
        sa.Column("year", sa.Integer(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("canonical_url", sa.Text(), nullable=True),
        sa.Column("parent_work_id", sa.Text(), nullable=True),
        sa.CheckConstraint("jurisdiction ~ '^IN(-[A-Z]{2})?$'", name="ck_work_jurisdiction"),
        sa.CheckConstraint(
            "status IN ('in_force', 'partially_in_force', 'not_in_force', 'repealed')",
            name="ck_work_status",
        ),
        sa.CheckConstraint(
            "work_type IN ('act', 'rule', 'regulation', 'notification', 'order')",
            name="ck_work_type",
        ),
        sa.ForeignKeyConstraint(
            ["parent_work_id"],
            ["legal_work.work_id"],
        ),
        sa.PrimaryKeyConstraint("work_id"),
    )
    op.create_index(
        "ix_legal_work_title_trgm",
        "legal_work",
        ["title"],
        unique=False,
        postgresql_using="gin",
        postgresql_ops={"title": "gin_trgm_ops"},
    )
    op.create_table(
        "source_registry",
        sa.Column("source_id", sa.Text(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("base_url", sa.Text(), nullable=False),
        sa.Column("access_method", sa.Text(), nullable=False),
        sa.Column("permission_status", sa.Text(), server_default="pending", nullable=False),
        sa.Column("refresh_cadence", sa.Text(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.CheckConstraint(
            "permission_status IN ('cleared', 'pending', 'denied')", name="ck_source_permission"
        ),
        sa.PrimaryKeyConstraint("source_id"),
    )
    op.create_table(
        "provision",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("work_id", sa.Text(), nullable=False),
        sa.Column("eid", sa.Text(), nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("parent_id", sa.Uuid(), nullable=True),
        sa.Column("ordinal", sa.Integer(), nullable=False),
        sa.Column("heading", sa.Text(), nullable=True),
        sa.CheckConstraint(
            "kind IN ('preamble', 'part', 'chapter', 'section', 'subsection', 'clause', 'subclause', 'proviso', 'explanation', 'schedule', 'paragraph')",
            name="ck_provision_kind",
        ),
        sa.ForeignKeyConstraint(
            ["parent_id"],
            ["provision.id"],
        ),
        sa.ForeignKeyConstraint(
            ["work_id"],
            ["legal_work.work_id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("work_id", "eid", name="uq_provision_eid"),
    )
    op.create_index("ix_provision_parent", "provision", ["parent_id"], unique=False)
    op.create_table(
        "source_snapshot",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("source_id", sa.Text(), nullable=False),
        sa.Column("url", sa.Text(), nullable=False),
        sa.Column("retrieved_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("sha256", sa.Text(), nullable=False),
        sa.Column("object_uri", sa.Text(), nullable=False),
        sa.Column("media_type", sa.Text(), nullable=False),
        sa.Column("parser_version", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["source_registry.source_id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("source_id", "sha256", name="uq_snapshot_content"),
    )
    op.create_table(
        "amendment_event",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("amending_work_id", sa.Text(), nullable=False),
        sa.Column("action", sa.Text(), nullable=False),
        sa.Column("notified_on", sa.Date(), nullable=True),
        sa.Column("effective_on", sa.Date(), nullable=False),
        sa.Column("source_snapshot_id", sa.Uuid(), nullable=False),
        sa.Column("review_status", sa.Text(), server_default="pending", nullable=False),
        sa.Column("reviewer", sa.Text(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.CheckConstraint(
            "action IN ('insert', 'substitute', 'omit', 'repeal', 'commence')",
            name="ck_amendment_action",
        ),
        sa.CheckConstraint(
            "review_status = 'pending' OR (reviewer IS NOT NULL AND reviewed_at IS NOT NULL)",
            name="ck_amendment_reviewed_by",
        ),
        sa.CheckConstraint(
            "review_status IN ('pending', 'approved', 'rejected')", name="ck_amendment_review"
        ),
        sa.ForeignKeyConstraint(
            ["amending_work_id"],
            ["legal_work.work_id"],
        ),
        sa.ForeignKeyConstraint(
            ["source_snapshot_id"],
            ["source_snapshot.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_amendment_effective_on", "amendment_event", ["effective_on"], unique=False)
    op.create_table(
        "judgment",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("court", sa.Text(), nullable=False),
        sa.Column("bench", sa.Text(), nullable=True),
        sa.Column("case_number", sa.Text(), nullable=False),
        sa.Column("neutral_citation", sa.Text(), nullable=True),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("decided_on", sa.Date(), nullable=False),
        sa.Column("source_snapshot_id", sa.Uuid(), nullable=False),
        sa.CheckConstraint("court IN ('SCI', 'MHC')", name="ck_judgment_court"),
        sa.ForeignKeyConstraint(
            ["source_snapshot_id"],
            ["source_snapshot.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("neutral_citation"),
    )
    op.create_table(
        "judgment_provision",
        sa.Column("judgment_id", sa.Uuid(), nullable=False),
        sa.Column("provision_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(
            ["judgment_id"],
            ["judgment.id"],
        ),
        sa.ForeignKeyConstraint(
            ["provision_id"],
            ["provision.id"],
        ),
        sa.PrimaryKeyConstraint("judgment_id", "provision_id"),
    )
    op.create_table(
        "provision_version",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("provision_id", sa.Uuid(), nullable=False),
        sa.Column("language", sa.Text(), server_default="en", nullable=False),
        sa.Column("authoritative", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("valid_period", postgresql.DATERANGE(), nullable=False),
        sa.Column(
            "recorded_period",
            postgresql.TSTZRANGE(),
            server_default=sa.text("tstzrange(now(), NULL, '[)')"),
            nullable=False,
        ),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("amendment_event_id", sa.Uuid(), nullable=True),
        sa.Column("source_snapshot_id", sa.Uuid(), nullable=False),
        sa.Column("text_sha256", sa.Text(), nullable=False),
        postgresql.ExcludeConstraint(
            (sa.column("provision_id"), "="),
            (sa.column("language"), "="),
            (sa.column("valid_period"), "&&"),
            where=sa.text("upper_inf(recorded_period)"),
            using="gist",
            name="ex_one_version_per_day",
        ),
        sa.CheckConstraint("language IN ('en', 'ta', 'hi')", name="ck_version_language"),
        sa.CheckConstraint(
            "status IN ('in_force', 'not_commenced', 'omitted', 'repealed')",
            name="ck_version_status",
        ),
        sa.CheckConstraint(
            "NOT isempty(recorded_period) AND NOT lower_inf(recorded_period)",
            name="ck_version_recorded_from",
        ),
        sa.CheckConstraint(
            "NOT isempty(valid_period) AND NOT lower_inf(valid_period)",
            name="ck_version_valid_from",
        ),
        sa.ForeignKeyConstraint(
            ["amendment_event_id"],
            ["amendment_event.id"],
        ),
        sa.ForeignKeyConstraint(
            ["provision_id"],
            ["provision.id"],
        ),
        sa.ForeignKeyConstraint(
            ["source_snapshot_id"],
            ["source_snapshot.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "passage",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("provision_version_id", sa.Uuid(), nullable=True),
        sa.Column("judgment_id", sa.Uuid(), nullable=True),
        sa.Column("paragraph_no", sa.Integer(), nullable=True),
        sa.Column("tenant_id", sa.Uuid(), nullable=True),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column(
            "tsv",
            postgresql.TSVECTOR(),
            sa.Computed("to_tsvector('english', text)", persisted=True),
            nullable=False,
        ),
        sa.Column("embedding", Vector(), nullable=True),
        sa.Column("embedding_model", sa.Text(), nullable=True),
        sa.Column("valid_period", postgresql.DATERANGE(), nullable=False),
        sa.Column("jurisdiction", sa.Text(), nullable=False),
        sa.Column("work_type", sa.Text(), nullable=True),
        sa.CheckConstraint("jurisdiction ~ '^IN(-[A-Z]{2})?$'", name="ck_passage_jurisdiction"),
        sa.CheckConstraint(
            "(provision_version_id IS NULL) <> (judgment_id IS NULL)", name="ck_passage_origin"
        ),
        sa.ForeignKeyConstraint(
            ["judgment_id"],
            ["judgment.id"],
        ),
        sa.ForeignKeyConstraint(
            ["provision_version_id"],
            ["provision_version.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_passage_judgment", "passage", ["judgment_id"], unique=False)
    op.create_index("ix_passage_jurisdiction", "passage", ["jurisdiction"], unique=False)
    op.create_index(
        "ix_passage_provision_version", "passage", ["provision_version_id"], unique=False
    )
    op.create_index("ix_passage_tsv", "passage", ["tsv"], unique=False, postgresql_using="gin")
    op.create_index(
        "ix_passage_valid_period",
        "passage",
        ["valid_period"],
        unique=False,
        postgresql_using="gist",
    )


def downgrade() -> None:
    # Extensions are left installed: they may be shared with other schemas.
    op.drop_index("ix_passage_valid_period", table_name="passage", postgresql_using="gist")
    op.drop_index("ix_passage_tsv", table_name="passage", postgresql_using="gin")
    op.drop_index("ix_passage_provision_version", table_name="passage")
    op.drop_index("ix_passage_jurisdiction", table_name="passage")
    op.drop_index("ix_passage_judgment", table_name="passage")
    op.drop_table("passage")
    op.drop_table("provision_version")
    op.drop_table("judgment_provision")
    op.drop_table("judgment")
    op.drop_index("ix_amendment_effective_on", table_name="amendment_event")
    op.drop_table("amendment_event")
    op.drop_table("source_snapshot")
    op.drop_index("ix_provision_parent", table_name="provision")
    op.drop_table("provision")
    op.drop_table("source_registry")
    op.drop_index(
        "ix_legal_work_title_trgm",
        table_name="legal_work",
        postgresql_using="gin",
        postgresql_ops={"title": "gin_trgm_ops"},
    )
    op.drop_table("legal_work")
