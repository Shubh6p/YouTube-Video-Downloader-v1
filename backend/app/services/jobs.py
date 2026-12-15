"""In-memory download job manager and concurrency controller."""

import logging
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
import secrets
import shutil
import subprocess
import threading
from typing import Dict, Optional, Callable, Any

from app.config import settings
from app.core.errors import make_app_error
from app.models.schemas import JobSnapshot, ErrorDetail
from app.utils.urls import parse_youtube_url
from app.utils.procs import kill_process_tree

logger = logging.getLogger(__name__)


@dataclass
class JobRecord:
    job_id: str
    url: str
    video_id: str
    format_id: str
    title: Optional[str] = None
    status: str = "queued"
    stage: str = "Queued..."
    progress: float = 0.0
    downloaded_bytes: Optional[int] = None
    total_bytes: Optional[int] = None
    speed_bps: Optional[float] = None
    speed: Optional[str] = None
    eta: Optional[int] = None
    filename: Optional[str] = None
    file_path: Optional[Path] = None  # Internal only, never serialized
    error: Optional[ErrorDetail] = None
    process: Optional[subprocess.Popen] = None  # Internal only
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None


class JobManager:
    def __init__(self, max_concurrent: int = 2):
        self._lock = threading.RLock()
        self._jobs: Dict[str, JobRecord] = {}
        self._executor = ThreadPoolExecutor(max_workers=max_concurrent)
        self._worker_fn: Optional[Callable[[JobRecord], None]] = None

    def register_worker(self, worker_fn: Callable[[JobRecord], None]) -> None:
        """Register the runner execution routine."""
        self._worker_fn = worker_fn

    def create(self, url: str, format_id: str, title: Optional[str] = None) -> JobRecord:
        parsed = parse_youtube_url(url)
        job_id = secrets.token_urlsafe(8)

        job = JobRecord(
            job_id=job_id,
            url=parsed.canonical_url,
            video_id=parsed.video_id,
            format_id=format_id,
            title=title,
        )

        with self._lock:
            # Evict oldest if beyond 100 entries
            if len(self._jobs) >= 100:
                oldest_id = min(self._jobs.keys(), key=lambda k: self._jobs[k].created_at)
                self._jobs.pop(oldest_id, None)

            self._jobs[job_id] = job

        logger.info(f"Job created: {job_id} for video {parsed.video_id} (format {format_id})")

        # Submit to thread pool
        if self._worker_fn:
            self._executor.submit(self._worker_fn, job)

        return job

    def get(self, job_id: str) -> JobRecord:
        with self._lock:
            job = self._jobs.get(job_id)
            if not job:
                raise make_app_error("JOB_NOT_FOUND")
            return job

    def update(self, job_id: str, **fields: Any) -> JobRecord:
        with self._lock:
            job = self._jobs.get(job_id)
            if not job:
                raise make_app_error("JOB_NOT_FOUND")
            for k, v in fields.items():
                if hasattr(job, k):
                    setattr(job, k, v)
            return job

    def snapshot(self, job_id: str) -> JobSnapshot:
        with self._lock:
            job = self._jobs.get(job_id)
            if not job:
                raise make_app_error("JOB_NOT_FOUND")
            return JobSnapshot(
                job_id=job.job_id,
                status=job.status,
                stage=job.stage,
                progress=job.progress,
                downloaded_bytes=job.downloaded_bytes,
                total_bytes=job.total_bytes,
                speed_bps=job.speed_bps,
                speed=job.speed,
                eta=job.eta,
                filename=job.filename,
                error=job.error,
            )

    def cancel(self, job_id: str) -> JobSnapshot:
        with self._lock:
            job = self._jobs.get(job_id)
            if not job:
                raise make_app_error("JOB_NOT_FOUND")

            if job.status in ("completed", "failed", "cancelled"):
                return self.snapshot(job_id)

            logger.info(f"Cancelling job {job_id} (status was {job.status})")
            job.status = "cancelled"
            job.stage = "Cancelled"

            # Kill process tree immediately if active
            if job.process:
                kill_process_tree(job.process)

        return self.snapshot(job_id)

    def clean_orphaned_temp(self) -> None:
        """Wipe any dangling temp subdirectories from prior runs."""
        temp_dir = settings.TEMP_DIR
        if temp_dir.exists():
            for child in temp_dir.iterdir():
                if child.is_dir():
                    try:
                        shutil.rmtree(child, ignore_errors=True)
                    except Exception:
                        pass


job_manager = JobManager(max_concurrent=settings.MAX_CONCURRENT_DOWNLOADS)
