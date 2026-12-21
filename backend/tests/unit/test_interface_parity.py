"""Rule 1: REST and MCP expose the same operations over the same contracts.

If you add a REST operation, add the MCP tool with the same name and models (or vice versa).
"""

import asyncio
from typing import Any

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel

from lip.answering.schemas import LegalAnswer, QuestionRequest
from lip.changes.schemas import (
    ChangesQuery,
    ComplianceUpdates,
    ComplianceUpdatesQuery,
    LegalChanges,
)
from lip.corpus.schemas import LegalSource
from lip.interfaces.mcp.server import build_mcp_server
from lip.main import create_app
from lip.retrieval.schemas import SearchQuery, SearchResults

# operation -> (request model or None, response model)
OPERATIONS: dict[str, tuple[type[BaseModel] | None, type[BaseModel]]] = {
    "ask_legal_question": (QuestionRequest, LegalAnswer),
    "search_indian_law": (SearchQuery, SearchResults),
    "get_legal_source": (None, LegalSource),
    "get_law_amendments": (ChangesQuery, LegalChanges),
    "get_compliance_updates": (ComplianceUpdatesQuery, ComplianceUpdates),
}


def _without_titles(schema: Any) -> Any:
    """Drop decorative ``title`` annotations (the MCP SDK omits them); keep fields named title."""
    if isinstance(schema, dict):
        return {
            k: (
                {n: _without_titles(s) for n, s in v.items()}
                if k == "properties"
                else _without_titles(v)
            )
            for k, v in schema.items()
            if not (k == "title" and isinstance(v, str))
        }
    if isinstance(schema, list):
        return [_without_titles(s) for s in schema]
    return schema


def _mcp_tools() -> dict[str, Any]:
    tools = asyncio.run(build_mcp_server().list_tools())
    return {t.name: t for t in tools}


def _rest_operation_ids() -> set[str]:
    spec = create_app().openapi()
    return {
        op["operationId"]
        for path, methods in spec["paths"].items()
        if path.startswith("/v1/")
        for op in methods.values()
    }


def test_same_operation_names() -> None:
    assert _rest_operation_ids() == set(OPERATIONS) == set(_mcp_tools())


@pytest.mark.parametrize("name", sorted(OPERATIONS))
def test_mcp_tool_uses_the_rest_contracts(name: str) -> None:
    request_model, response_model = OPERATIONS[name]
    tool = _mcp_tools()[name]

    assert tool.output_schema["title"] == response_model.__name__
    assert _without_titles(tool.output_schema["properties"]) == _without_titles(
        response_model.model_json_schema()["properties"]
    )
    if request_model is not None:
        defs = tool.input_schema["$defs"]
        assert _without_titles(defs[request_model.__name__]["properties"]) == _without_titles(
            request_model.model_json_schema()["properties"]
        )


@pytest.mark.parametrize("name", sorted(OPERATIONS))
def test_mcp_tools_are_read_only(name: str) -> None:
    annotations = _mcp_tools()[name].annotations
    assert annotations.read_only_hint is True
    assert annotations.destructive_hint is False


def test_mcp_served_over_streamable_http(client: TestClient) -> None:
    headers = {
        "Accept": "application/json, text/event-stream",
        "Content-Type": "application/json",
    }
    init = client.post(
        "/mcp/",
        headers=headers,
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": "parity-test", "version": "0"},
            },
        },
    )
    assert init.status_code == 200
    version = init.json()["result"]["protocolVersion"]

    listed = client.post(
        "/mcp/",
        headers={**headers, "MCP-Protocol-Version": version},
        json={"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
    )
    names = {t["name"] for t in listed.json()["result"]["tools"]}
    assert names == set(OPERATIONS)


def test_mcp_rejects_unlisted_host() -> None:
    """DNS-rebinding protection is on: only configured hosts may reach /mcp."""
    with TestClient(create_app(), base_url="http://evil.example") as c:
        r = c.post("/mcp/", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    assert r.status_code == 421
