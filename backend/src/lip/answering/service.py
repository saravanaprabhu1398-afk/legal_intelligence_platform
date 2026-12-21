"""The single reasoning path (rule 1). Every interface calls ``answer``; none reimplements it."""

from sqlalchemy.orm import Session

from lip.answering.schemas import LegalAnswer, QuestionRequest
from lip.platform.errors import NotImplementedYet


def answer(session: Session, request: QuestionRequest) -> LegalAnswer:
    """Grounded, cited answer (ARCHITECTURE.md §6). Phase 1, issues S1-S4."""
    raise NotImplementedYet("ask_legal_question", phase=1)
