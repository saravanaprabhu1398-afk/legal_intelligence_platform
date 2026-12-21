"""API entrypoint: ``uvicorn --factory lip.main:create_app``.

Composes the REST router, the Admin API (Phase 4) and the MCP server on one FastAPI app, so every
client shares the same services, auth and audit path (rule 1). MCP is served at ``/mcp/``.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from mcp.server.transport_security import TransportSecuritySettings

from lip.interfaces.mcp.server import build_mcp_server
from lip.interfaces.rest.errors import register_error_handlers
from lip.interfaces.rest.routes import router as rest_router
from lip.platform.settings import Settings, get_settings


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    mcp = build_mcp_server()
    mcp_app = mcp.streamable_http_app(
        streamable_http_path="/",
        stateless_http=True,
        json_response=True,
        transport_security=TransportSecuritySettings(
            allowed_hosts=settings.mcp_allowed_hosts,
            allowed_origins=settings.mcp_allowed_origins,
        ),
    )

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        async with mcp.session_manager.run():
            yield

    app = FastAPI(
        title="Indian Legal Intelligence Platform API",
        version="0.1.0",
        summary="Verified, time-aware Indian legal information over REST and MCP.",
        lifespan=lifespan,
    )
    register_error_handlers(app)
    app.include_router(rest_router)

    @app.get("/healthz", tags=["ops"], include_in_schema=False)
    def healthz() -> dict[str, str]:
        return {"status": "ok"}

    app.mount("/mcp", mcp_app)
    return app
