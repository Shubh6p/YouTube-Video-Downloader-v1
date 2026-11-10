#!/usr/bin/env bash
set -e

DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )/.." && pwd )"
cd "$DIR"

if ! python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' >/dev/null 2>&1; then
    echo "Python 3.10 or newer is required. Please install or upgrade Python (e.g. brew install python)."
    exit 1
fi

if [ ! -d ".venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv .venv
fi

echo "Checking Python dependencies..."
./.venv/bin/python3 -m pip install -r backend/requirements.txt >/dev/null

if [ ! -d "frontend/dist" ]; then
    echo "Building frontend..."
    cd frontend
    npm ci
    npm run build
    cd ..
fi

echo "Starting YouTube Downloader..."
./.venv/bin/python3 backend/run.py

