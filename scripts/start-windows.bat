@echo off
setlocal

cd /d "%~dp0\.."

echo Checking Python 3.10+...
python -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
if errorlevel 1 (
    echo Python 3.10 or newer is required. Download it from https://www.python.org/downloads/
    pause
    exit /b 1
)

echo Checking virtual environment...
if not exist ".venv" (
    echo Creating virtual environment...
    python -m venv .venv
)

echo Checking dependencies...
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt >nul 2>&1

echo Checking frontend build...
if not exist "frontend\dist" (
    echo Building frontend...
    cd frontend
    call npm ci
    call npm run build
    cd ..
)

echo Starting YouTube Downloader...
.\.venv\Scripts\python.exe backend\run.py
if errorlevel 1 (
    pause
)

