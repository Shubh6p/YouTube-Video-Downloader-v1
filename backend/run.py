"""Application entry point: dependency check, server start, browser launch."""

import os
import socket
import sys
import threading
import time
import webbrowser
from pathlib import Path

# Add backend directory to path so `import app...` works smoothly
sys.path.insert(0, str(Path(__file__).resolve().parent))

import uvicorn
from app.config import settings
from app.core.logging import setup_logging


def check_port_available(host: str, port: int) -> bool:
    """Check if the given host and port are free to bind."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(1.0)
        result = sock.connect_ex((host, port))
        # connect_ex returns 0 if port is open/in use
        return result != 0


def open_browser_delayed(url: str, delay_seconds: float = 1.5):
    """Wait briefly for server spin-up, then open default web browser."""
    def _open():
        time.sleep(delay_seconds)
        webbrowser.open(url)
    threading.Thread(target=_open, daemon=True).start()


def main():
    settings.resolve_paths()
    setup_logging(settings.LOG_DIR, settings.LOG_LEVEL)

    # Python version check
    if sys.version_info < (3, 10):
        print(f"ERROR: Python 3.10+ required. Current version is {sys.version}", file=sys.stderr)
        sys.exit(1)

    # Check port availability
    if not check_port_available(settings.HOST, settings.PORT):
        print(
            f"Port {settings.PORT} is already in use. Close the other program or set PORT in .env.",
            file=sys.stderr,
        )
        sys.exit(1)

    url = f"http://{settings.HOST}:{settings.PORT}"
    if settings.OPEN_BROWSER:
        open_browser_delayed(url)

    print(f"Starting YouTube Downloader on {url}")
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        log_level=settings.LOG_LEVEL.lower(),
        access_log=False,
    )


if __name__ == "__main__":
    main()

