# Tenant isolation suite (Phase 4)

Connects as the application role with tenant A's context and tries to read tenant B's data through
every table, REST endpoint, MCP tool, cache and log query (ARCHITECTURE.md §8, step 6).
These tests are CI gates. The framework is `owner:claude`; adding cases that follow it can be `owner:copilot`.
