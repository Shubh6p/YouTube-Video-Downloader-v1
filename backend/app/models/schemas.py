"""Pydantic schemas mirroring the API contract in specification 5.3."""

from typing import List, Optional
from pydantic import BaseModel, Field


class ErrorDetail(BaseModel):
    code: str
    message: str
    hint: Optional[str] = None
    request_id: Optional[str] = None


class VideoFormat(BaseModel):
    format_id: str
    quality: str
    ext: str
    has_video: bool
    has_audio: bool
    approx_size_bytes: Optional[int] = None


class VideoInfo(BaseModel):
    id: str
    title: str
    thumbnail: str
    duration: int
    uploader: str
    formats: List[VideoFormat]


class VideoInfoRequest(BaseModel):
    url: str


class DownloadRequest(BaseModel):
    url: str
    format_id: str = "best"
    title: Optional[str] = None


class DownloadJobResponse(BaseModel):
    job_id: str
    status: str


class DependencyStatus(BaseModel):
    available: bool
    version: Optional[str] = None
    name: Optional[str] = None


class DiagnosticsResponse(BaseModel):
    app_version: str
    python: str
    yt_dlp: str
    ffmpeg: DependencyStatus
    js_runtime: DependencyStatus
    download_dir_writable: bool
    free_disk_bytes: int
    update_command: str


class JobSnapshot(BaseModel):
    job_id: str
    status: str
    stage: str
    progress: float
    downloaded_bytes: Optional[int] = None
    total_bytes: Optional[int] = None
    speed_bps: Optional[float] = None
    speed: Optional[str] = None
    eta: Optional[int] = None
    filename: Optional[str] = None
    error: Optional[ErrorDetail] = None
