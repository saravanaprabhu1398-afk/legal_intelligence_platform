"""Worker entrypoint: ``python -m lip.worker``.

Runs ingestion, indexing, change detection, webhook delivery and scheduled eval jobs on a
Postgres-backed queue (ARCHITECTURE.md §3). No jobs are registered until Phase 2.
"""

import logging

log = logging.getLogger("lip.worker")


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    log.info("lip worker: no jobs registered yet (Phase 2, docs/EXECUTION_PLAN.md)")


if __name__ == "__main__":
    main()
