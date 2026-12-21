# ADR-0003: Tenant isolation through Postgres row-level security

- Status: Accepted (implementation Phase 4) · 2026-12-21
- Context: ARCHITECTURE.md §8; rule 2

## Decision
The tenant is derived only from a validated credential. Each transaction calls
`set_config('app.tenant_id', <tenant>, true)` (`lip.platform.db.unit_of_work`). Every tenant-scoped
table has `ENABLE` + `FORCE ROW LEVEL SECURITY` with policies on `current_setting('app.tenant_id')`.
The application role has no `BYPASSRLS`. Migrations use a separate role.

## Why
Isolation that depends on every query remembering a `WHERE tenant_id = ...` will eventually fail,
especially with many contributors and agents. RLS makes the database refuse cross-tenant reads.

## Consequences
- Request contracts reject unknown fields, so a `tenant_id` in input fails validation.
- Caches are keyed by tenant; jobs carry and set tenant context.
- An isolation test suite (CI gate) attacks every table, endpoint, MCP tool, cache and log path.
