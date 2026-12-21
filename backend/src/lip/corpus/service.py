"""Read services over the corpus."""

from uuid import UUID

from sqlalchemy.orm import Session

from lip.corpus.schemas import LegalSource
from lip.platform.errors import NotImplementedYet


def get_source(session: Session, provision_id: UUID) -> LegalSource:
    """A provision, its source snapshots and version history. Phase 1, issue C3."""
    raise NotImplementedYet("get_legal_source", phase=1)
