"""Global exception handler and error response structure."""

import logging
import uuid
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.errors import AppError, make_app_error

logger = logging.getLogger(__name__)


def register_error_handlers(app: FastAPI) -> None:
    """Register AppError and generic 500 error handlers on FastAPI."""

    @app.exception_handler(AppError)
    async def app_error_handler(request: Request, exc: AppError):
        req_id = getattr(request.state, "request_id", uuid.uuid4().hex[:8])
        logger.warning(f"[{req_id}] Handled AppError ({exc.code}): {exc.message}")
        content = {
            "error": {
                "code": exc.code,
                "message": exc.message,
                "hint": exc.hint,
                "request_id": req_id,
            }
        }
        return JSONResponse(status_code=exc.http_status, content=content)

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(request: Request, exc: RequestValidationError):
        req_id = getattr(request.state, "request_id", uuid.uuid4().hex[:8])
        err = make_app_error("INVALID_URL")
        logger.info(f"[{req_id}] Request validation error: {exc}")
        content = {
            "error": {
                "code": err.code,
                "message": err.message,
                "hint": err.hint,
                "request_id": req_id,
            }
        }
        return JSONResponse(status_code=400, content=content)

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(request: Request, exc: StarletteHTTPException):
        req_id = getattr(request.state, "request_id", uuid.uuid4().hex[:8])
        code = "NOT_FOUND" if exc.status_code == 404 else "SERVER_ERROR"
        content = {
            "error": {
                "code": code,
                "message": str(exc.detail),
                "hint": None,
                "request_id": req_id,
            }
        }
        return JSONResponse(status_code=exc.status_code, content=content)

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        req_id = getattr(request.state, "request_id", uuid.uuid4().hex[:8])
        logger.error(f"[{req_id}] Unhandled server exception: {exc}", exc_info=True)
        err = make_app_error("SERVER_ERROR")
        content = {
            "error": {
                "code": err.code,
                "message": err.message,
                "hint": f"See logs/app.log (reference: {req_id}).",
                "request_id": req_id,
            }
        }
        return JSONResponse(status_code=500, content=content)

