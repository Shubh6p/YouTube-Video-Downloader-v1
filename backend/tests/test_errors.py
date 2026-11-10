"""Tests for error mapping and yt-dlp error parsing per specification 5.2."""

import pytest
from app.core.errors import map_ytdlp_error, make_app_error


SAMPLE_ERROR_MAPPINGS = [
    ("Sign in to confirm you’re not a bot", "BOT_CHECK"),
    ("Private video. Sign in if you've been granted access", "PRIVATE_OR_RESTRICTED"),
    ("This video is unavailable", "VIDEO_UNAVAILABLE"),
    ("The video has been removed by the uploader", "VIDEO_UNAVAILABLE"),
    ("This live event will begin in 2 hours", "LIVE_NOT_SUPPORTED"),
    ("Premieres in 10 minutes", "LIVE_NOT_SUPPORTED"),
    ("Requested format is not available", "NO_FORMAT_AVAILABLE"),
    ("HTTP Error 429: Too Many Requests", "RATE_LIMITED"),
    ("ffmpeg not found! Please install or provide path", "FFMPEG_MISSING"),
    ("Errno 28: No space left on device", "DISK_FULL"),
    ("urlopen error [Errno 11001] getaddrinfo failed", "NETWORK_ERROR"),
    ("Connection reset by peer", "NETWORK_ERROR"),
    ("Unable to extract video data", "EXTRACTION_ERROR"),
    ("Some completely random and unmapped error line", "EXTRACTION_ERROR"),
]


@pytest.mark.parametrize("text, expected_code", SAMPLE_ERROR_MAPPINGS)
def test_map_ytdlp_error(text, expected_code):
    err = map_ytdlp_error(text)
    assert err.code == expected_code
    assert err.message is not None
    assert err.hint is not None or expected_code == "CANCELLED"

