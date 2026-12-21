"""The answer envelope shared by every client (ARCHITECTURE.md §6; product plan §6).

The tenant is never part of a request: it comes from the validated credential (rule 2).
``ContractModel`` forbids unknown fields, so a ``tenant_id`` in a request body is rejected.
"""

from datetime import date, datetime
from enum import StrEnum
from uuid import UUID

from pydantic import Field

from lip.corpus.schemas import ContractModel, Jurisdiction

FactValue = str | int | float | bool


class AnswerStatus(StrEnum):
    ANSWERED = "answered"
    NEEDS_CONTEXT = "needs_context"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"
    UNSUPPORTED = "unsupported"


class AsOfSource(StrEnum):
    EXPLICIT = "explicit"
    INCIDENT_DATE = "incident_date"
    DEFAULT_TODAY = "default_today"


class QuestionContext(ContractModel):
    jurisdiction: list[Jurisdiction] | None = Field(
        default=None, description="Defaults to the caller's operating states."
    )
    as_of_date: date | None = Field(
        default=None, description="Apply the law in force on this date."
    )
    incident_date: date | None = Field(
        default=None, description="When the facts happened; used as as_of_date if that is absent."
    )
    facts: dict[str, FactValue] = Field(
        default_factory=dict, description="Material facts, e.g. {'employees': 12}."
    )


class QuestionRequest(ContractModel):
    question: str = Field(min_length=3, max_length=4000)
    context: QuestionContext = Field(default_factory=QuestionContext)


class Evidence(ContractModel):
    passage_id: UUID
    source_version_id: UUID | None
    judgment_id: UUID | None
    work_id: str | None
    provision_eid: str | None
    cited_text: str = Field(description="Exact span from the passage; verified deterministically.")
    canonical_url: str | None


class Claim(ContractModel):
    text: str
    evidence: list[Evidence] = Field(min_length=1)


class Answer(ContractModel):
    summary: str
    claims: list[Claim]


class AnswerWarning(ContractModel):
    code: str = Field(examples=["TRANSITION_PERIOD", "AS_OF_DEFAULTED", "CONFLICTING_AUTHORITY"])
    message: str


class LegalAnswer(ContractModel):
    request_id: str
    status: AnswerStatus
    applied_jurisdiction: list[Jurisdiction]
    as_of_date: date
    as_of_source: AsOfSource
    answer: Answer | None = Field(description="Present only when status is 'answered'.")
    clarifying_questions: list[str] = Field(default_factory=list)
    warnings: list[AnswerWarning] = Field(default_factory=list)
    human_review_required: bool
    retrieved_at: datetime
    corpus_knowledge_time: datetime | None
