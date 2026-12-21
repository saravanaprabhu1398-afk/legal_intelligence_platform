"""Hybrid retrieval: citation lookup + full-text + vector, filtered by jurisdiction and date."""

from sqlalchemy.orm import Session

from lip.platform.errors import NotImplementedYet
from lip.retrieval.schemas import SearchQuery, SearchResults


def search(session: Session, query: SearchQuery) -> SearchResults:
    """Ranked passages in force on ``query.as_of_date``. Phase 1, issues S1 + C3."""
    raise NotImplementedYet("search_indian_law", phase=1)
