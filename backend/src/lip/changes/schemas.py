"""Legal-change and compliance-update contracts (REST + MCP)."""

from datetime import date, datetime
from enum import StrEnum
from uuid import UUID

from pydantic import Field

from lip.corpus.schemas import ContractModel, Jurisdiction


class ChangeAction(StrEnum):
    INSERT = "insert"
    SUBSTITUTE = "substitute"
    OMIT = "omit"
    REPEAL = "repeal"
    COMMENCE = "commence"


class AlertStatus(StrEnum):
    CANDIDATE = "candidate"
    IN_REVIEW = "in_review"
    APPROVED = "approved"
    DELIVERED = "delivered"
    ACKNOWLEDGED = "acknowledged"
    DISMISSED = "dismissed"
    RETRACTED = "retracted"


class ChangesQuery(ContractModel):
    jurisdiction: list[Jurisdiction] | None = None
    effective_from: date | None = Field(default=None, description="Changes effective on/after.")
    effective_to: date | None = Field(default=None, description="Changes effective before.")
    limit: int = Field(default=20, ge=1, le=100)


class LegalChange(ContractModel):
    change_id: UUID
    amending_work_id: str
    action: ChangeAction
    affected_provisions: list[str] = Field(description="Provision eIds, prefixed by work_id.")
    notified_on: date | None
    effective_on: date
    source_snapshot_id: UUID
    approved_at: datetime


class LegalChanges(ContractModel):
    request_id: str
    changes: list[LegalChange]


class ComplianceUpdatesQuery(ContractModel):
    status: list[AlertStatus] | None = None
    limit: int = Field(default=20, ge=1, le=100)


class ComplianceUpdate(ContractModel):
    alert_id: UUID
    change_id: UUID
    status: AlertStatus
    title: str
    effective_on: date
    relevance_rationale: str
    reviewer: str | None
    acknowledged_at: datetime | None


class ComplianceUpdates(ContractModel):
    request_id: str
    updates: list[ComplianceUpdate]
