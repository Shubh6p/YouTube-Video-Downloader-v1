"""YouTube metadata extraction and format normalization."""

import asyncio
import time
from typing import Dict, Any, List, Optional, Tuple
import yt_dlp

from app.core.errors import make_app_error, map_ytdlp_error
from app.models.schemas import VideoInfo, VideoFormat
from app.utils.urls import parse_youtube_url

# Standard resolution rungs per spec 5.5
RUNGS = [2160, 1440, 1080, 720, 480, 360]

# Simple in-memory cache: {video_id: (timestamp, VideoInfo)}
_CACHE: Dict[str, Tuple[float, VideoInfo]] = {}
CACHE_TTL_SECONDS = 600
CACHE_MAX_ENTRIES = 50

# yt-dlp format selector mappings matching downloader.py exactly
SELECTOR_MAP: Dict[str, str] = {
    "best": "bv*+ba/b",
    "2160": "bv*[height<=2160]+ba/b[height<=2160]",
    "1440": "bv*[height<=1440]+ba/b[height<=1440]",
    "1080": "bv*[height<=1080]+ba/b[height<=1080]",
    "720": "bv*[height<=720]+ba/b[height<=720]",
    "480": "bv*[height<=480]+ba/b[height<=480]",
    "360": "bv*[height<=360]+ba/b[height<=360]",
    "audio": "ba/b",
}


def _match_rung(height: Optional[int]) -> Optional[int]:
    """Bucket height to nearest standard rung within ~10% margin."""
    if not height:
        return None
    for rung in RUNGS:
        if abs(height - rung) <= (rung * 0.12):
            return rung
    return None


def _calculate_selector_size(ydl: yt_dlp.YoutubeDL, formats: List[Dict[str, Any]], selector_str: str) -> Optional[int]:
    """
    Calculate the exact combined file size of the formats that yt-dlp will select,
    accounting for format sorting (-S res,ext:mp4:m4a).
    """
    try:
        selector = ydl.build_format_selector(selector_str)
        matched = list(selector({"formats": formats}))
        if not matched:
            return None

        total_bytes = 0
        found_any = False

        for f in matched:
            # If merged format (e.g. video+audio), it might have requested_formats
            sub_formats = f.get("requested_formats") or [f]
            for sub in sub_formats:
                sz = sub.get("filesize") or sub.get("filesize_approx")
                if sz and sz > 0:
                    total_bytes += sz
                    found_any = True

        return total_bytes if found_any else None
    except Exception:
        return None


def _build_format_options(info: Dict[str, Any]) -> List[VideoFormat]:
    """
    Build clean format options from raw yt-dlp info with accurate sizes.
    Evaluates yt-dlp format selectors matching downloader.py to produce realistic estimates.
    """
    raw_formats = info.get("formats") or []
    detected_rungs = set()
    max_height = 0
    has_audio = False

    for f in raw_formats:
        vcodec = f.get("vcodec")
        acodec = f.get("acodec")
        height = f.get("height")

        if acodec and acodec != "none":
            has_audio = True

        if vcodec and vcodec != "none" and height:
            if height > max_height:
                max_height = height
            matched = _match_rung(height)
            if matched:
                detected_rungs.add(matched)

    # Initialize a lightweight YoutubeDL instance to evaluate exact stream selection
    ydl_opts = {
        "quiet": True,
        "format_sort": ["res", "ext:mp4:m4a"],
    }
    ydl = yt_dlp.YoutubeDL(ydl_opts)

    options: List[VideoFormat] = []

    # 1. Best available option
    best_label = f"Best available ({max_height}p)" if max_height > 0 else "Best available"
    best_size = _calculate_selector_size(ydl, raw_formats, SELECTOR_MAP["best"])
    options.append(
        VideoFormat(
            format_id="best",
            quality=best_label,
            ext="mp4",
            has_video=True,
            has_audio=True,
            approx_size_bytes=best_size,
        )
    )

    # 2. Add individual standard rungs in descending order
    for rung in RUNGS:
        if rung in detected_rungs:
            selector_str = SELECTOR_MAP.get(str(rung), f"bv*[height<={rung}]+ba/b[height<={rung}]")
            rung_size = _calculate_selector_size(ydl, raw_formats, selector_str)

            options.append(
                VideoFormat(
                    format_id=str(rung),
                    quality=f"{rung}p",
                    ext="mp4",
                    has_video=True,
                    has_audio=True,
                    approx_size_bytes=rung_size,
                )
            )

    # 3. Audio only option (if audio stream exists)
    if has_audio:
        audio_size = _calculate_selector_size(ydl, raw_formats, SELECTOR_MAP["audio"])
        options.append(
            VideoFormat(
                format_id="audio",
                quality="Audio only (MP3)",
                ext="mp3",
                has_video=False,
                has_audio=True,
                approx_size_bytes=audio_size,
            )
        )

    return options


def _extract_sync(canonical_url: str) -> Dict[str, Any]:
    """Execute yt-dlp Python API synchronously in worker thread."""
    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "skip_download": True,
        "ignoreconfig": True,
        "socket_timeout": 30,
    }
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            return ydl.extract_info(canonical_url, download=False)
    except yt_dlp.utils.DownloadError as e:
        raise map_ytdlp_error(str(e))
    except Exception as e:
        raise map_ytdlp_error(str(e))


async def get_video_info(url: str) -> VideoInfo:
    """Extract metadata for a YouTube URL off the main event loop, with caching."""
    parsed = parse_youtube_url(url)
    video_id = parsed.video_id
    now = time.time()

    # Check cache
    if video_id in _CACHE:
        cached_time, cached_info = _CACHE[video_id]
        if now - cached_time < CACHE_TTL_SECONDS:
            return cached_info

    # Extract info in background thread
    raw_info = await asyncio.to_thread(_extract_sync, parsed.canonical_url)

    if raw_info.get("is_live"):
        raise make_app_error("LIVE_NOT_SUPPORTED")

    title = raw_info.get("title") or "YouTube Video"
    thumbnail = raw_info.get("thumbnail") or ""
    duration = int(raw_info.get("duration") or 0)
    uploader = raw_info.get("uploader") or raw_info.get("channel") or "Unknown"

    formats = _build_format_options(raw_info)

    video_info = VideoInfo(
        id=video_id,
        title=title,
        thumbnail=thumbnail,
        duration=duration,
        uploader=uploader,
        formats=formats,
    )

    # Evict oldest if cache is full
    if len(_CACHE) >= CACHE_MAX_ENTRIES:
        oldest_key = min(_CACHE.keys(), key=lambda k: _CACHE[k][0])
        _CACHE.pop(oldest_key, None)

    _CACHE[video_id] = (now, video_info)
    return video_info
