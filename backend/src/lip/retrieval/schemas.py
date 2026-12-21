"""Search contract (REST ``GET /v1/legal/search`` and MCP ``search_indian_law``)."""

from datetime import date
from uuid import UUID

from pydantic import Field

from lip.corpus.schemas import ContractModel, Jurisdiction, VersionStatus, WorkType


class SearchQuery(ContractModel):
    q: str = Field(min_length=2, max_length=500, description="Words, a citation, or a question.")
    jurisdiction: list[Jurisdiction] | None = Field(
        default=None, description="Defaults to the caller's coverage profile."
    )
    as_of_date: date | None = Field(
        default=None, description="Only versions in force on this date. Defaults to today."
    )
    work_types: list[WorkType] | None = None
    limit: int = Field(default=10, ge=1, le=50)


class SearchHit(ContractModel):
    passage_id: UUID
    source_version_id: UUID | None
    judgment_id: UUID | None
    work_id: str | None
    title: str
    provision_eid: str | None
    jurisdiction: Jurisdiction
    snippet: str
    score: float
    valid_from: date
    valid_to: date | None
    status: VersionStatus | None


class SearchResults(ContractModel):
    request_id: str
    as_of_date: date
    applied_jurisdiction: list[Jurisdiction]
    hits: list[SearchHit]
