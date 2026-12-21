"""REST ``/v1`` routes. Each route is a thin call into a service (rule 1).

``operation_id`` equals the matching MCP tool name; ``tests/unit/test_interface_parity.py`` keeps
REST and MCP exposing the same operations with the same contracts.
"""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from lip.answering import service as answering
from lip.answering.schemas import LegalAnswer, QuestionRequest
from lip.changes import service as changes
from lip.changes.schemas import (
    ChangesQuery,
    ComplianceUpdates,
    ComplianceUpdatesQuery,
    LegalChanges,
)
from lip.corpus import service as corpus
from lip.corpus.schemas import LegalSource
from lip.interfaces.rest.deps import db_session
from lip.retrieval import service as retrieval
from lip.retrieval.schemas import SearchQuery, SearchResults

router = APIRouter(prefix="/v1")
DbSession = Annotated[Session, Depends(db_session)]


@router.post("/legal/questions", operation_id="ask_legal_question", tags=["legal"])
def ask_legal_question(request: QuestionRequest, session: DbSession) -> LegalAnswer:
    """Answer a legal question with verified citations, or say why it cannot."""
    return answering.answer(session, request)


@router.get("/legal/search", operation_id="search_indian_law", tags=["legal"])
def search_indian_law(query: Annotated[SearchQuery, Query()], session: DbSession) -> SearchResults:
    """Ranked laws, sections and judgments in force on the as-of date."""
    return retrieval.search(session, query)


@router.get("/legal/sources/{provision_id}", operation_id="get_legal_source", tags=["legal"])
def get_legal_source(provision_id: UUID, session: DbSession) -> LegalSource:
    """A provision's verified source snapshots and full version history."""
    return corpus.get_source(session, provision_id)


@router.get("/legal/changes", operation_id="get_law_amendments", tags=["legal"])
def get_law_amendments(query: Annotated[ChangesQuery, Query()], session: DbSession) -> LegalChanges:
    """Approved, source-backed legal changes and their effective dates."""
    return changes.list_changes(session, query)


@router.get("/compliance/updates", operation_id="get_compliance_updates", tags=["compliance"])
def get_compliance_updates(
    query: Annotated[ComplianceUpdatesQuery, Query()], session: DbSession
) -> ComplianceUpdates:
    """The calling organization's reviewed compliance alerts."""
    return changes.list_compliance_updates(session, query)
