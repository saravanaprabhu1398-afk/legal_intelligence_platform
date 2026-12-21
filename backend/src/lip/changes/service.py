"""Read services for approved legal changes and tenant compliance updates."""

from sqlalchemy.orm import Session

from lip.changes.schemas import (
    ChangesQuery,
    ComplianceUpdates,
    ComplianceUpdatesQuery,
    LegalChanges,
)
from lip.platform.errors import NotImplementedYet


def list_changes(session: Session, query: ChangesQuery) -> LegalChanges:
    """Approved, source-backed legal changes. Phase 2/5."""
    raise NotImplementedYet("get_law_amendments", phase=5)


def list_compliance_updates(session: Session, query: ComplianceUpdatesQuery) -> ComplianceUpdates:
    """The caller's tenant alerts. Tenant-scoped via credentials (rule 2). Phase 5."""
    raise NotImplementedYet("get_compliance_updates", phase=5)
