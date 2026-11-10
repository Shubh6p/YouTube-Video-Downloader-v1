"""Tests for JobManager and download lifecycle."""

import pytest
from app.services.jobs import JobManager
from app.core.errors import AppError


def test_job_create_and_snapshot():
    manager = JobManager(max_concurrent=2)
    url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
    job = manager.create(url, "720")
    assert job.status == "queued"
    assert job.video_id == "dQw4w9WgXcQ"

    snapshot = manager.snapshot(job.job_id)
    assert snapshot.job_id == job.job_id
    assert not hasattr(snapshot, "file_path")


def test_job_cancellation():
    manager = JobManager(max_concurrent=1)
    url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
    job = manager.create(url, "best")

    snap = manager.cancel(job.job_id)
    assert snap.status == "cancelled"

    snap2 = manager.cancel(job.job_id)
    assert snap2.status == "cancelled"


def test_job_not_found():
    manager = JobManager()
    with pytest.raises(AppError) as exc_info:
        manager.get("non-existent-id")
    assert exc_info.value.code == "JOB_NOT_FOUND"
