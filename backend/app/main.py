"""FastAPI application factory, error handling, security, static serving."""

from contextlib import asynccontextmanager
import logging
from pathlib import Path
import uuid

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.core.logging import setup_logging
from app.core.handlers import register_error_handlers
from app.core.security import SecurityMiddleware
from app.api.routes import router as api_router
from app.api.websocket import router as ws_router

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown events."""
    settings.resolve_paths()
    setup_logging(settings.LOG_DIR, settings.LOG_LEVEL)

    # Print loud warning if bound to non-local address
    if settings.HOST not in ("127.0.0.1", "localhost"):
        logger.warning(
            "*** WARNING: You are exposing the downloader beyond this computer. "
            "Do not port-forward this app. ***"
        )

    logger.info(f"Starting YouTube Downloader v{settings.APP_VERSION}")
    yield
    logger.info("Shutting down YouTube Downloader")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="YouTube Downloader",
        version=settings.APP_VERSION,
        lifespan=lifespan,
    )

    # Attach request_id middleware
    @app.middleware("http")
    async def request_id_middleware(request: Request, call_next):
        request.state.request_id = uuid.uuid4().hex[:8]
        response = await call_next(request)
        return response

    # Add security middleware (Host & Origin validation)
    app.add_middleware(SecurityMiddleware)

    # Register standard AppError handlers
    register_error_handlers(app)

    # Core health check
    @app.get("/api/health")
    async def health():
        return {"status": "ok"}

    # Include REST API routes and WebSocket routes
    app.include_router(api_router)
    app.include_router(ws_router)

    # Mount frontend static files if dist exists (production mode)
    dist_dir = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
    if dist_dir.exists():
        assets_dir = dist_dir / "assets"
        if assets_dir.exists():
            app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

        @app.get("/{full_path:path}")
        async def serve_spa(full_path: str):
            # Let API routes pass through
            if full_path.startswith("api/") or full_path.startswith("ws/"):
                return JSONResponse(status_code=404, content={"error": "Not found"})
            file_path = dist_dir / full_path
            if file_path.is_file():
                return FileResponse(file_path)
            return FileResponse(dist_dir / "index.html")

    return app


app = create_app()
