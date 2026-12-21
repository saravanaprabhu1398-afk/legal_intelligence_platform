"""Map domain errors to HTTP responses with a stable error body."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from lip.platform.errors import LipError, NotFound, NotImplementedYet

_STATUS: dict[type[LipError], int] = {NotImplementedYet: 501, NotFound: 404}


async def _handle(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, LipError)
    status = next((code for cls, code in _STATUS.items() if isinstance(exc, cls)), 400)
    return JSONResponse(
        status_code=status, content={"error": {"code": exc.code, "message": str(exc)}}
    )


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(LipError, _handle)
