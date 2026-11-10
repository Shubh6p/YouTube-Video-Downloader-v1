"""YouTube URL validation and canonicalisation per specification 5.1."""

import re
import urllib.parse
from typing import NamedTuple

from app.core.errors import make_app_error

ALLOWED_HOSTS = {
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "music.youtube.com",
    "youtu.be",
}

VIDEO_ID_REGEX = re.compile(r"^[A-Za-z0-9_-]{11}$")


class ParsedUrl(NamedTuple):
    video_id: str
    canonical_url: str


def parse_youtube_url(raw: str) -> ParsedUrl:
    """
    Validate raw user URL input and extract the canonical YouTube URL and 11-char ID.

    Rules in order:
    1. Trim whitespace. Reject empty, >2048 chars, or containing control characters or whitespace inside.
    2. If no scheme but starts with youtube.com/, www., m., music., or youtu.be/, prepend https://.
    3. Scheme must be http or https. Reject file:, ftp:, javascript:, data:, etc.
    4. Hostname (lower-cased) must exactly equal one of allowed hosts. Reject userinfo and non-default ports.
    5. Extract ID: youtu.be/<id>, /watch?v=<id>, /shorts/<id>, /live/<id>, /embed/<id>, /v/<id>. Must match ^[A-Za-z0-9_-]{11}$.
    6. Playlist-only URL (/playlist?list=... with no video) returns PLAYLIST_NOT_SUPPORTED.
    7. Return https://www.youtube.com/watch?v=<id>.
    """
    if not isinstance(raw, str):
        raise make_app_error("INVALID_URL")

    # Rule 1: Check for control characters or newlines anywhere in raw input first
    if re.search(r"[\x00-\x1f\x7f-\x9f]", raw):
        raise make_app_error("INVALID_URL")

    s = raw.strip()

    if not s or len(s) > 2048:
        raise make_app_error("INVALID_URL")

    # Reject whitespace inside trimmed string
    if re.search(r"\s", s):
        raise make_app_error("INVALID_URL")

    # Reject URLs beginning with - (prevents flag injection in subprocesses)
    if s.startswith("-"):
        raise make_app_error("INVALID_URL")

    # Rule 2: Prepend https:// if starts with recognized domain patterns without scheme
    lower_s = s.lower()
    for prefix in ("youtube.com/", "www.youtube.com/", "m.youtube.com/", "music.youtube.com/", "youtu.be/"):
        if lower_s.startswith(prefix):
            s = "https://" + s
            break

    # Parse URL
    try:
        parsed = urllib.parse.urlsplit(s)
    except Exception:
        raise make_app_error("INVALID_URL")

    # Rule 3: Scheme check
    if parsed.scheme.lower() not in ("http", "https"):
        raise make_app_error("INVALID_URL")

    # Rule 4: Reject userinfo or explicit non-standard ports
    if parsed.username or parsed.password:
        raise make_app_error("INVALID_URL")

    if parsed.port is not None:
        if (parsed.scheme.lower() == "http" and parsed.port != 80) or (
            parsed.scheme.lower() == "https" and parsed.port != 443
        ):
            raise make_app_error("INVALID_URL")

    hostname = (parsed.hostname or "").lower()
    if hostname not in ALLOWED_HOSTS:
        raise make_app_error("INVALID_URL")

    path = parsed.path
    query = urllib.parse.parse_qs(parsed.query)

    # Rule 6: Playlist-only URL
    if path.rstrip("/") == "/playlist":
        if "v" not in query:
            raise make_app_error("PLAYLIST_NOT_SUPPORTED")

    video_id = None

    # Rule 5: Extract ID
    if hostname == "youtu.be":
        # path is /<id>
        parts = [p for p in path.split("/") if p]
        if parts:
            video_id = parts[0]
    else:
        # Host is one of youtube.com variants
        if path.rstrip("/") == "/watch":
            v_list = query.get("v")
            if v_list and len(v_list) > 0:
                video_id = v_list[0]
        else:
            for seg in ("/shorts/", "/live/", "/embed/", "/v/"):
                if path.startswith(seg):
                    rem = path[len(seg):]
                    parts = [p for p in rem.split("/") if p]
                    if parts:
                        video_id = parts[0]
                    break

    if not video_id or not VIDEO_ID_REGEX.match(video_id):
        raise make_app_error("INVALID_URL")

    canonical_url = f"https://www.youtube.com/watch?v={video_id}"
    return ParsedUrl(video_id=video_id, canonical_url=canonical_url)
