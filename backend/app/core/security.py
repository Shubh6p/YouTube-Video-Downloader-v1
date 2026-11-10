"""Security middleware and validation checks per specification 5.10."""

import logging
from typing import Set
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from app.config import settings

logger = logging.getLogger(__name__)

# Allowed Host headers to defeat DNS rebinding attacks
ALLOWED_HOSTS: Set[str] = {
    "127.0.0.1",
    "localhost",
    f"127.0.0.1:{settings.PORT}",
    f"localhost:{settings.PORT}",
}

# Allowed Origins for state-mutating requests (POST, WebSocket)
ALLOWED_ORIGINS: Set[str] = {
    f"http://127.0.0.1:{settings.PORT}",
    f"http://localhost:{settings.PORT}",
    "http://localhost:5173",  # Vite dev server proxy/origin
    "http://127.0.0.1:5173",
}


class SecurityMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # 1. Host header validation
        host = request.headers.get("host")
        if host:
            # Strip port for base host check if present
            base_host = host.split(":")[0]
            if base_host not in ("127.0.0.1", "localhost") and host not in ALLOWED_HOSTS:
                logger.warning(f"Rejected forbidden Host header: {host}")
                return JSONResponse(
                    status_code=403,
                    content={
                        "error": {
                            "code": "ORIGIN_NOT_ALLOWED",
                            "message": "Request blocked for security reasons.",
                            "hint": "Open the app at http://127.0.0.1:8000.",
                        }
                    },
                )

        # 2. Origin validation on state-modifying POST requests
        if request.method == "POST":
            origin = request.headers.get("origin")
            if origin and origin not in ALLOWED_ORIGINS:
                logger.warning(f"Rejected forbidden Origin on POST: {origin}")
                return JSONResponse(
                    status_code=403,
                    content={
                        "error": {
                            "code": "ORIGIN_NOT_ALLOWED",
                            "message": "Request blocked for security reasons.",
                            "hint": "Open the app at http://127.0.0.1:8000.",
                        }
                    },
                )

        # 3. Content-length check on incoming requests (reject payloads > 1MB)
        content_length = request.headers.get("content-length")
        if content_length and int(content_length) > 1024 * 1024:
            return JSONResponse(
                status_code=413,
                content={
                    "error": {
                        "code": "INVALID_REQUEST",
                        "message": "Request body too large.",
                        "hint": None,
                    }
                },
            )

        return await call_next(request)

