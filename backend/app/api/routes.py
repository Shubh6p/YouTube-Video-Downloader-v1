"""API route handlers."""

import mimetypes
from pathlib import Path
from fastapi import APIRouter, Response, status
from fastapi.responses import FileResponse
from app.models.schemas import (
    VideoInfoRequest,
    VideoInfo,
    DiagnosticsResponse,
    DownloadRequest,
    DownloadJobResponse,
    JobSnapshot,
)
from app.config import settings
from app.services.extractor import get_video_info
from app.services.deps import get_diagnostics
from app.services.jobs import job_manager
import app.services.downloader  # Ensure worker registration is executed
from app.core.errors import make_app_error

router = APIRouter(prefix="/api")

ALLOWED_FORMAT_IDS = {"best", "2160", "1440", "1080", "720", "480", "360", "audio"}


@router.get("/diagnostics", response_model=DiagnosticsResponse)
async def diagnostics_endpoint():
    """Returns versions, dependencies, and environment diagnostics."""
    return get_diagnostics()


@router.post("/video/info", response_model=VideoInfo)
async def video_info_endpoint(req: VideoInfoRequest):
    """Validate YouTube URL and return metadata with normalized format choices."""
    return await get_video_info(req.url)


@router.post("/download", response_model=DownloadJobResponse, status_code=status.HTTP_202_ACCEPTED)
async def create_download_job(req: DownloadRequest, response: Response):
    """Queue a download job. Returns immediately with HTTP 202."""
    if req.format_id not in ALLOWED_FORMAT_IDS:
        raise make_app_error("NO_FORMAT_AVAILABLE")

    job = job_manager.create(req.url, req.format_id)
    return DownloadJobResponse(job_id=job.job_id, status=job.status)


@router.get("/download/{job_id}", response_model=JobSnapshot)
async def get_job_status(job_id: str):
    """Return latest job snapshot (polling fallback)."""
    return job_manager.snapshot(job_id)


@router.post("/download/{job_id}/cancel", response_model=JobSnapshot)
async def cancel_download_job(job_id: str):
    """Idempotently cancel download job."""
    return job_manager.cancel(job_id)


@router.get("/download/{job_id}/file")
async def get_downloaded_file(job_id: str):
    """
    Stream finished file as an attachment per specification 5.9.
    Requires completed status, resolves internal file_path, and verifies containment
    within DOWNLOAD_DIR to eliminate path traversal vulnerabilities.
    """
    job = job_manager.get(job_id)

    if job.status != "completed":
        raise make_app_error("JOB_NOT_READY")

    if not job.file_path or not job.file_path.exists():
        raise make_app_error("JOB_NOT_FOUND")

    resolved_path = job.file_path.resolve()
    resolved_download_dir = settings.DOWNLOAD_DIR.resolve()

    # Path-containment verification
    try:
        resolved_path.relative_to(resolved_download_dir)
    except ValueError:
        raise make_app_error("JOB_NOT_FOUND")

    media_type, _ = mimetypes.guess_type(str(resolved_path))
    if not media_type:
        media_type = "application/octet-stream"

    return FileResponse(
        path=resolved_path,
        filename=job.filename or resolved_path.name,
        media_type=media_type,
    )
