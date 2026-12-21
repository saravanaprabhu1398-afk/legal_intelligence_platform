# ADR-0002: Bitemporal provision versions

- Status: Accepted · 2026-12-21
- Context: ARCHITECTURE.md §5; rules 4 and 8

## Decision
Law text is stored per **provision** (stable identity, Akoma Ntoso-style `eid`) in **provision
versions**, each with two half-open ranges:
- `valid_period` (daterange): when the law applies. Drives every `as_of` query.
- `recorded_period` (tstzrange): when the corpus held that belief.

Rows are never updated in place. Amendments and corrections close `recorded_period` and insert rows.
A partial GiST exclusion constraint guarantees at most one current version per provision and
language on any day.

## Why
Historical "as of" questions must not silently use today's law, and audits must be able to show
exactly what the system knew when it answered.

## Consequences
- `lip.corpus.temporal.version_as_of(..., known_at=...)` is the only sanctioned lookup.
- Partial commencement is modelled per provision; repealed provisions keep their history.
- Passages for retrieval are derived and rebuildable; they copy `valid_period` for filtering.
