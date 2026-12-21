"""Remote MCP server: read-only tools over the same services as REST (ARCHITECTURE.md §7.2).

Tools take and return the same Pydantic contracts as their REST twins, so their JSON schemas match.
Authorization (OAuth resource server, per-tool scopes) arrives in Phase 4. Until then, never
expose this beyond localhost.
"""

from collections.abc import Callable
from uuid import UUID

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp_types import ToolAnnotations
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
from lip.platform.db import unit_of_work
from lip.platform.errors import LipError
from lip.retrieval import service as retrieval
from lip.retrieval.schemas import SearchQuery, SearchResults

READ_ONLY = ToolAnnotations(
    read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=False
)

INSTRUCTIONS = (
    "Verified Indian law: Central (IN) and Tamil Nadu (IN-TN) in the pilot. "
    "Every answer carries an "
    "as_of_date and citations to stored source versions. Respect the 'status' field: "
    "'needs_context' means ask the user the clarifying questions; 'insufficient_evidence' and "
    "'unsupported' mean do not answer from your own knowledge. This is legal information, "
    "not legal advice."
)


def _call[T, R](fn: Callable[[Session, T], R], arg: T) -> R:
    """Run a service in one unit of work; show anticipated domain errors as tool errors.

    Phase 4 replaces ``None`` with the tenant derived from the validated access token (rule 2).
    """
    try:
        with unit_of_work(tenant_id=None) as session:
            return fn(session, arg)
    except LipError as exc:
        raise ToolError(f"{exc.code}: {exc}") from exc


def build_mcp_server() -> MCPServer:
    mcp: MCPServer = MCPServer(
        name="indian-legal-intelligence", instructions=INSTRUCTIONS, version="0.1.0"
    )

    @mcp.tool(
        name="ask_legal_question",
        description="Answer a question about Indian law with verified citations, the applied "
        "jurisdiction and as-of date. May instead return clarifying questions or an honest "
        "'insufficient_evidence' / 'unsupported' status.",
        annotations=READ_ONLY,
    )
    def ask_legal_question(request: QuestionRequest) -> LegalAnswer:
        return _call(answering.answer, request)

    @mcp.tool(
        name="search_indian_law",
        description="Search Acts, Rules, notifications and judgments in force on a date. Accepts "
        "plain words or a citation such as 'section 2(y) Code on Wages'.",
        annotations=READ_ONLY,
    )
    def search_indian_law(query: SearchQuery) -> SearchResults:
        return _call(retrieval.search, query)

    @mcp.tool(
        name="get_legal_source",
        description="Get a provision's verified source snapshots and its full version history.",
        annotations=READ_ONLY,
    )
    def get_legal_source(provision_id: UUID) -> LegalSource:
        return _call(corpus.get_source, provision_id)

    @mcp.tool(
        name="get_law_amendments",
        description="List approved, source-backed legal changes with their effective dates.",
        annotations=READ_ONLY,
    )
    def get_law_amendments(query: ChangesQuery) -> LegalChanges:
        return _call(changes.list_changes, query)

    @mcp.tool(
        name="get_compliance_updates",
        description="List the calling organization's reviewed compliance alerts and their status.",
        annotations=READ_ONLY,
    )
    def get_compliance_updates(query: ComplianceUpdatesQuery) -> ComplianceUpdates:
        return _call(changes.list_compliance_updates, query)

    return mcp
