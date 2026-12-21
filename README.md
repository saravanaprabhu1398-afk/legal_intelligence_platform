# Indian Legal Intelligence Platform

Verified, time-aware Indian legal information for enterprises, delivered over a REST API and a
remote MCP server. Every answer is tied to a stored source version, applies the law in force on an
explicit date, and says so honestly when the evidence isn't there.

**Status:** Phase 0 (foundation). Pilot scope: Central + Tamil Nadu law, employment and
establishment compliance. Not legal advice.

| Doc | What |
|---|---|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Product architecture |
| [docs/EXECUTION_PLAN.md](docs/EXECUTION_PLAN.md) | Phases, owners, how agent work is managed |
| [docs/adr/](docs/adr/) | Architecture decision records |
| [AGENTS.md](AGENTS.md) | Rules, commands and conventions for contributors and coding agents |

## Quick start

Needs Docker, [uv](https://docs.astral.sh/uv/) and Node 26.

```bash
docker compose -f infra/docker-compose.yml up -d --wait db

cd backend
uv sync
uv run alembic upgrade head
uv run pytest
uv run uvicorn --factory lip.main:create_app --reload   # http://localhost:8000/docs · MCP at /mcp/

cd ../frontend
npm ci && npm run dev                                     # http://localhost:3000
```
