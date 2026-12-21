"""Public contract types for the corpus (used by REST, MCP and other modules)."""

from datetime import date, datetime
from enum import StrEnum
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, StringConstraints

from lip.corpus.models import JURISDICTION_PATTERN

Jurisdiction = Annotated[str, StringConstraints(pattern=JURISDICTION_PATTERN)]
"""ISO 3166-2 code: ``IN`` (Union of India) or ``IN-XX`` (a state, e.g. ``IN-TN``)."""


class WorkType(StrEnum):
    ACT = "act"
    RULE = "rule"
    REGULATION = "regulation"
    NOTIFICATION = "notification"
    ORDER = "order"


class VersionStatus(StrEnum):
    IN_FORCE = "in_force"
    NOT_COMMENCED = "not_commenced"
    OMITTED = "omitted"
    REPEALED = "repealed"


class ContractModel(BaseModel):
    """Base for request/response contracts: unknown fields are rejected, never silently dropped."""

    model_config = ConfigDict(extra="forbid")


class SourceVersion(ContractModel):
    source_version_id: UUID
    language: str
    valid_from: date
    valid_to: date | None  # exclusive; None = open-ended
    status: VersionStatus
    authoritative: bool
    source_snapshot_id: UUID
    retrieved_at: datetime
    text: str


class LegalSource(ContractModel):
    """A provision with its verified source snapshots and full version history."""

    provision_id: UUID
    work_id: str
    work_title: str
    work_type: WorkType
    jurisdiction: Jurisdiction
    provision_eid: str
    canonical_url: str | None
    versions: list[SourceVersion]
