"""System dependency checks and diagnostics."""

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict, Any, Optional

import yt_dlp

from app.config import settings


def find_ffmpeg_binary() -> Optional[str]:
    """Find absolute path to ffmpeg.exe or return None."""
    if settings.FFMPEG_PATH and Path(settings.FFMPEG_PATH).is_file():
        return settings.FFMPEG_PATH

    on_path = shutil.which("ffmpeg")
    if on_path:
        return on_path

    # Common Windows paths
    candidates = [
        Path(r"C:\ffmpeg\ffmpeg-7.1-essentials_build\bin\ffmpeg.exe"),
        Path(r"C:\ffmpeg\bin\ffmpeg.exe"),
        Path(r"C:\Program Files\ffmpeg\bin\ffmpeg.exe"),
    ]
    for c in candidates:
        if c.is_file():
            return str(c)

    # Search C:\ffmpeg if present
    base_c = Path(r"C:\ffmpeg")
    if base_c.is_dir():
        for found in base_c.glob("**/ffmpeg.exe"):
            return str(found)

    return None


def get_ffmpeg_version(ffmpeg_bin: Optional[str] = None) -> Optional[str]:
    """Check if ffmpeg is executable and return its version."""
    candidate = ffmpeg_bin or find_ffmpeg_binary()
    if not candidate:
        return None

    try:
        res = subprocess.run(
            [candidate, "-version"],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=5,
            check=False,
        )
        if res.returncode == 0 and res.stdout:
            first_line = res.stdout.splitlines()[0]
            parts = first_line.split()
            if len(parts) >= 3 and parts[1] == "version":
                return parts[2]
            return first_line[:30]
    except Exception:
        pass
    return None


def get_js_runtime() -> Dict[str, Any]:
    """Detect available JS runtime (deno, node, or bun) for YouTube challenge solving."""
    for name in ("deno", "node", "bun"):
        found = shutil.which(name)
        if found:
            return {"available": True, "name": name, "path": found}

    node_path = Path(r"C:\Program Files\nodejs\node.exe")
    if node_path.is_file():
        return {"available": True, "name": "node", "path": str(node_path)}

    return {"available": False, "name": None, "path": None}


def check_download_dir() -> Dict[str, Any]:
    """Check if download directory is writable and compute free space."""
    dir_path = settings.DOWNLOAD_DIR
    dir_path.mkdir(parents=True, exist_ok=True)

    writable = False
    test_file = dir_path / ".probe_test"
    try:
        test_file.write_text("probe", encoding="utf-8")
        test_file.unlink(missing_ok=True)
        writable = True
    except Exception:
        writable = False

    free_bytes = 0
    try:
        usage = shutil.disk_usage(dir_path)
        free_bytes = usage.free
    except Exception:
        pass

    return {
        "writable": writable,
        "free_bytes": free_bytes,
    }


def get_diagnostics() -> Dict[str, Any]:
    """Assemble all system version and health information."""
    ffmpeg_ver = get_ffmpeg_version()
    js_rt = get_js_runtime()
    disk = check_download_dir()

    return {
        "app_version": settings.APP_VERSION,
        "python": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        "yt_dlp": getattr(yt_dlp, "version", None).__version__ if hasattr(yt_dlp, "version") else "unknown",
        "ffmpeg": {
            "available": ffmpeg_ver is not None,
            "version": ffmpeg_ver,
        },
        "js_runtime": {
            "available": js_rt["available"],
            "name": js_rt["name"],
        },
        "download_dir_writable": disk["writable"],
        "free_disk_bytes": disk["free_bytes"],
        "update_command": "python -m pip install -U yt-dlp",
    }
