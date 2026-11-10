"""Tests for URL validation and canonicalisation per specification 8.1."""

import pytest
from app.utils.urls import parse_youtube_url
from app.core.errors import AppError


VALID_URLS = [
    # Standard watch URL
    ("https://www.youtube.com/watch?v=dQw4w9WgXcQ", "dQw4w9WgXcQ"),
    # With extra query parameters that should be dropped
    ("https://www.youtube.com/watch?v=dQw4w9WgXcQ&list=PL12345&t=30s", "dQw4w9WgXcQ"),
    # youtu.be shortener
    ("https://youtu.be/dQw4w9WgXcQ", "dQw4w9WgXcQ"),
    ("https://youtu.be/dQw4w9WgXcQ?si=x", "dQw4w9WgXcQ"),
    # Shorts
    ("https://www.youtube.com/shorts/dQw4w9WgXcQ", "dQw4w9WgXcQ"),
    # Live URL
    ("https://www.youtube.com/live/dQw4w9WgXcQ", "dQw4w9WgXcQ"),
    # Embed URL
    ("https://www.youtube.com/embed/dQw4w9WgXcQ", "dQw4w9WgXcQ"),
    # Mobile hostname
    ("https://m.youtube.com/watch?v=dQw4w9WgXcQ", "dQw4w9WgXcQ"),
    # Music hostname
    ("https://music.youtube.com/watch?v=dQw4w9WgXcQ", "dQw4w9WgXcQ"),
    # No scheme
    ("youtube.com/watch?v=dQw4w9WgXcQ", "dQw4w9WgXcQ"),
    ("youtu.be/dQw4w9WgXcQ", "dQw4w9WgXcQ"),
]


@pytest.mark.parametrize("input_url, expected_id", VALID_URLS)
def test_valid_urls(input_url, expected_id):
    res = parse_youtube_url(input_url)
    assert res.video_id == expected_id
    assert res.canonical_url == f"https://www.youtube.com/watch?v={expected_id}"


INVALID_URLS = [
    "",
    "   ",
    "a" * 2050,
    "file:///etc/passwd",
    "http://localhost/x",
    "http://127.0.0.1/watch?v=dQw4w9WgXcQ",
    "https://youtube.com.evil.com/watch?v=dQw4w9WgXcQ",
    "https://user:pw@youtube.com/watch?v=dQw4w9WgXcQ",
    "javascript:alert(1)",
    "https://www.youtube.com/watch?v=short",  # < 11 chars
    "https://www.youtube.com/watch?v=toolongvideoid123",  # > 11 chars
    "-https://www.youtube.com/watch?v=dQw4w9WgXcQ",  # begins with '-'
    "https://www.youtube.com/watch?v=dQw4w9WgXcQ\n",
    "https://example.com/watch?v=dQw4w9WgXcQ",
]


@pytest.mark.parametrize("invalid_url", INVALID_URLS)
def test_invalid_urls(invalid_url):
    with pytest.raises(AppError) as exc_info:
        parse_youtube_url(invalid_url)
    assert exc_info.value.code == "INVALID_URL"


def test_playlist_only_url():
    playlist_url = "https://www.youtube.com/playlist?list=PL123456789"
    with pytest.raises(AppError) as exc_info:
        parse_youtube_url(playlist_url)
    assert exc_info.value.code == "PLAYLIST_NOT_SUPPORTED"

