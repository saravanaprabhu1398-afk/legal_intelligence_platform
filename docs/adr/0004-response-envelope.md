# ADR-0004: One response envelope and shared contracts for REST and MCP

- Status: Accepted · 2026-12-21
- Context: ARCHITECTURE.md §6, §7; product plan §6; rule 1

## Decision
Every legal answer uses the `LegalAnswer` envelope (`lip.answering.schemas`): `status`
(`answered | needs_context | insufficient_evidence | unsupported`), applied jurisdiction, `as_of_date`
and its source, claims with evidence spans, warnings, `human_review_required`, `corpus_knowledge_time`.
REST routes and MCP tools share operation names and Pydantic contracts and call the same service.

## Why
No parallel reasoning stacks per client. Honest non-answers are first-class results, not errors.

## Consequences
- `tests/unit/test_interface_parity.py` fails if REST and MCP diverge.
- MCP is mounted on the same FastAPI app (`/mcp/`, stateless Streamable HTTP, DNS-rebinding
  protection on) and gets OAuth resource-server authorization in Phase 4.
