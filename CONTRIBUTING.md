# Contributing to YouTube Downloader

Thank you for your interest in improving YouTube Downloader!

## 1. Development Setup

### Prerequisites
- **Python 3.10+**
- **Node.js 20+**
- **FFmpeg** on system PATH

### Setup Instructions
1. Clone the repository:
   ```bash
   git clone <repo-url>
   cd "YouTube Video Downloader GUI Version"
   ```
2. Create and activate a Python virtual environment:
   ```bash
   python -m venv .venv
   # Windows:
   .\.venv\Scripts\activate
   # Linux / macOS:
   source .venv/bin/activate
   ```
3. Install backend dependencies:
   ```bash
   pip install -r backend/requirements-dev.txt
   ```
4. Install frontend dependencies:
   ```bash
   cd frontend
   npm install
   cd ..
   ```

## 2. Running in Development Mode

Run the backend and frontend in separate terminals:
- **Backend:**
  ```bash
  python backend/run.py
  ```
- **Frontend (Vite dev server with HMR):**
  ```bash
  cd frontend
  npm run dev
  ```
Open `http://localhost:5173` in your browser. Requests to `/api` and `/ws` are proxied to `127.0.0.1:8000`.

## 3. Running Tests

- Run unit tests:
  ```bash
  pytest backend/tests/test_validation.py backend/tests/test_filename.py backend/tests/test_errors.py -v
  ```
- Type check and build frontend:
  ```bash
  cd frontend
  npx tsc -b
  npm run build
  ```

## 4. Code Standards & Scope

- Keep yt-dlp interactions strictly isolated to `extractor.py` and `downloader.py`.
- No raw tracebacks may leak to the client; always return structured `AppError` payloads.
- Subprocesses must never use `shell=True`. Arguments are always passed in list form.
- Use `pathlib.Path` everywhere.

## 5. Reporting Bugs

When filing a bug report, please include:
- Operating System and architecture
- Python and yt-dlp versions (found in the About dialog `ℹ️`)
- The `request_id` from the error message
- Relevant entries from `logs/app.log` (make sure any private URLs or personal details are redacted)

