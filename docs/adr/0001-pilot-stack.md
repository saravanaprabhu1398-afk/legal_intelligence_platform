# ADR-0001: Pilot stack is a Postgres-only modular monolith

- Status: Accepted · 2026-12-21
- Context: ARCHITECTURE.md §3, §16; Execution plan recommendation 2

## Decision
One Python codebase (FastAPI) deployed as an `api` service and a `worker` service, with PostgreSQL 16
as the only datastore: full-text search + `pg_trgm` + `pgvector` for retrieval, row-level security for
tenant isolation, and a Postgres-backed job queue. Next.js for the console. No OpenSearch, Redis or
Dagster/Airflow in the pilot.

## Why
Small team plus coding agents: fewer moving parts means fewer ways to break isolation and simpler
tests. The pilot corpus (Central + Tamil Nadu, one vertical) fits comfortably in Postgres.

## Consequences
- Module boundaries are enforced with import-linter so modules can be extracted later.
- Revisit OpenSearch when measured recall or latency on the eval set requires it.
- Revisit an orchestrator when ingestion pipelines multiply beyond scheduled jobs.
