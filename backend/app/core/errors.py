"""Application custom error model and exception mappings."""

from typing import Optional


class AppError(Exception):
    """Domain exception with stable error code, message, and hint."""

    def __init__(
        self,
        code: str,
        message: str,
        hint: Optional[str] = None,
        http_status: int = 400,
    ):
        super().__init__(message)
        self.code = code
        self.message = message
        self.hint = hint
        self.http_status = http_status


# Known error templates per spec 5.2
ERROR_SPECS = {
    "INVALID_URL": (
        "Please enter a valid YouTube URL.",
        "Supported: watch, youtu.be and Shorts links.",
        400,
    ),
    "PLAYLIST_NOT_SUPPORTED": (
        "Playlist links are not supported yet.",
        "Paste a link to a single video.",
        400,
    ),
    "VIDEO_UNAVAILABLE": (
        "This video is unavailable or cannot be accessed.",
        "It may be removed, private or region-locked.",
        404,
    ),
    "PRIVATE_OR_RESTRICTED": (
        "This video cannot be accessed.",
        "Private, members-only or age-restricted videos need a login, which this app does not support.",
        403,
    ),
    "BOT_CHECK": (
        "YouTube asked for verification before serving this video.",
        "Update yt-dlp, wait a while, or try another network.",
        403,
    ),
    "LIVE_NOT_SUPPORTED": (
        "Live streams and premieres cannot be downloaded.",
        "Try again after the stream has ended.",
        422,
    ),
    "NO_FORMAT_AVAILABLE": (
        "The selected quality is not available for this video.",
        "Choose another quality.",
        422,
    ),
    "EXTRACTION_ERROR": (
        "Could not read this video from YouTube.",
        "YouTube may have changed. Run: python -m pip install -U yt-dlp and restart.",
        502,
    ),
    "RATE_LIMITED": (
        "YouTube is limiting requests.",
        "Wait a few minutes and retry.",
        429,
    ),
    "NETWORK_ERROR": (
        "The download was interrupted.",
        "Check your internet connection and try again.",
        502,
    ),
    "FFMPEG_MISSING": (
        "FFmpeg is required to merge video and audio.",
        "Install FFmpeg and make sure it is on your PATH (see README).",
        503,
    ),
    "YTDLP_MISSING": (
        "yt-dlp is not installed.",
        "Run pip install -r backend/requirements.txt.",
        503,
    ),
    "DISK_FULL": (
        "Not enough free disk space.",
        "Free up space or change DOWNLOAD_DIR.",
        507,
    ),
    "JOB_NOT_FOUND": (
        "This download no longer exists.",
        "Start it again.",
        404,
    ),
    "JOB_NOT_READY": (
        "The file is not ready yet.",
        "Wait until the download completes.",
        409,
    ),
    "CANCELLED": (
        "Download cancelled.",
        None,
        200,
    ),
    "ORIGIN_NOT_ALLOWED": (
        "Request blocked for security reasons.",
        "Open the app at http://127.0.0.1:8000.",
        403,
    ),
    "SERVER_ERROR": (
        "Something went wrong on the server.",
        "See logs/app.log (reference: request_id).",
        500,
    ),
}


def make_app_error(code: str, custom_message: Optional[str] = None, custom_hint: Optional[str] = None) -> AppError:
    """Instantiate an AppError using default definition or custom overrides."""
    default_msg, default_hint, status = ERROR_SPECS.get(
        code,
        (
            "Something went wrong on the server.",
            "See logs/app.log (reference: request_id).",
            500,
        ),
    )
    return AppError(
        code=code,
        message=custom_message or default_msg,
        hint=custom_hint if custom_hint is not None else default_hint,
        http_status=status,
    )


def map_ytdlp_error(text: str) -> AppError:
    """Map yt-dlp output or exception string to standard AppError using substring matching."""
    lower = text.lower()

    if "sign in to confirm" in lower or "not a bot" in lower:
        return make_app_error("BOT_CHECK")

    if any(
        k in lower
        for k in (
            "private video",
            "members-only",
            "join this channel",
            "confirm your age",
            "age-restricted",
            "sign in to",
        )
    ):
        return make_app_error("PRIVATE_OR_RESTRICTED")

    if any(
        k in lower
        for k in (
            "video unavailable",
            "this video is unavailable",
            "this video is not available",
            "has been removed",
            "does not exist",
            "blocked it in your country",
            "terminated",
        )
    ):
        return make_app_error("VIDEO_UNAVAILABLE")

    if any(k in lower for k in ("live event will begin", "premieres in", "is live")):
        return make_app_error("LIVE_NOT_SUPPORTED")

    if "requested format is not available" in lower:
        return make_app_error("NO_FORMAT_AVAILABLE")

    if "http error 429" in lower or "too many requests" in lower:
        return make_app_error("RATE_LIMITED")

    if any(k in lower for k in ("ffmpeg not found", "ffprobe and ffmpeg not found", "postprocessing: ffmpeg")):
        return make_app_error("FFMPEG_MISSING")

    if any(k in lower for k in ("no space left on device", "enospc", "errno 28")):
        return make_app_error("DISK_FULL")

    if any(
        k in lower
        for k in (
            "getaddrinfo",
            "temporary failure in name resolution",
            "timed out",
            "connection reset",
            "unable to download",
            "incompleteread",
            "urlopen error",
        )
    ):
        return make_app_error("NETWORK_ERROR")

    if any(k in lower for k in ("unable to extract", "please report this issue", "unsupported url")):
        return make_app_error("EXTRACTION_ERROR")

    return make_app_error("EXTRACTION_ERROR")
