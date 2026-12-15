# YouTube Downloader

*A local-first, open-source video downloader interface powered by yt-dlp, for content you are authorised to download or where downloading is otherwise permitted.*

---

## 1. Features
- **Local-first & private:** Runs completely on your own machine. No external analytics, cloud servers, or third-party tracking.
- **Accurate quality detection:** Shows only qualities that actually exist on YouTube for the selected video.
- **Real-time live progress:** Live speed (e.g. `4.2 MiB/s`), downloaded/total bytes, ETA, and clear stage labels (`Downloading video`, `Merging video and audio`).
- **Smooth cancellation:** Cleanly cancels downloads and kills running process trees without leaving partial files or temp directories behind.
- **Dark, Light & System theme:** Built-in theme switcher with flash-prevention and system color-scheme detection.
- **Security-hardened:** Bound to `127.0.0.1` by default with Host and Origin header validation to protect against DNS rebinding and cross-origin attacks.

---

## 2. Requirements
- **Python 3.10+**
- **Node.js 20+**
- **FFmpeg:** Required for merging video and audio streams (1080p, 720p) and converting audio to MP3.
- *(Optional)* **JavaScript Runtime:** Deno or Node.js to assist yt-dlp with YouTube player challenge solving.

---

## 3. Installation & Quick Start

### One-Command Launchers
- **Windows:** Double-click or run `Launch YouTube Downloader.bat`
- **Linux / macOS:** Run `./start.sh`

### Manual Setup

#### Windows
1. Install Python 3.10+ (ensure **Add python.exe to PATH** is checked) and Node.js.
2. Install FFmpeg:
   ```cmd
   winget install Gyan.FFmpeg.Essentials
   ```
3. Open a terminal in the project directory:
   ```cmd
   python -m venv .venv
   .\.venv\Scripts\activate
   pip install -r backend/requirements.txt
   cd frontend
   npm install
   npm run build
   cd ..
   python backend/run.py
   ```

#### Linux (Debian / Ubuntu)
1. Install dependencies:
   ```bash
   sudo apt update
   sudo apt install -y python3 python3-venv ffmpeg nodejs npm
   ```
2. Set up and start:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r backend/requirements.txt
   cd frontend && npm install && npm run build && cd ..
   python3 backend/run.py
   ```

#### macOS
1. Install dependencies via Homebrew:
   ```bash
   brew install python node ffmpeg
   ```
2. Set up and start:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r backend/requirements.txt
   cd frontend && npm install && npm run build && cd ..
   python3 backend/run.py
   ```

The app will open automatically in your browser at `http://127.0.0.1:8000`.

---

## 4. Configuration (`.env`)

Configuration is managed via `.env` in the project root:

| Variable | Default | Description |
|---|---|---|
| `HOST` | `127.0.0.1` | Local bind address. Keep as `127.0.0.1`. |
| `PORT` | `8000` | Web server port. |
| `DOWNLOAD_DIR` | `./downloads` | Directory where completed downloads are stored. |
| `TEMP_DIR` | `./temp` | Directory for in-progress download segments. Cleaned automatically. |
| `LOG_DIR` | `./logs` | Application rotating log output directory (`logs/app.log`). |
| `MAX_CONCURRENT_DOWNLOADS` | `2` | Maximum parallel downloads. Extra jobs remain queued. |
| `FFMPEG_PATH` | `""` | Optional explicit full path to `ffmpeg.exe` if not on PATH. |
| `OPEN_BROWSER` | `true` | Automatically open default browser when starting `run.py`. |
| `LOG_LEVEL` | `INFO` | Logging verbosity (`INFO`, `DEBUG`, `WARNING`, `ERROR`). |

---

## 5. Development Mode

To run with Hot Module Replacement (HMR) on the frontend:
1. Terminal 1 (Backend):
   ```bash
   python backend/run.py
   ```
2. Terminal 2 (Frontend Dev Server):
   ```bash
   cd frontend
   npm run dev
   ```
Open `http://localhost:5173`. Requests to `/api` and `/ws` are forwarded to the backend.

---

## 6. Updating yt-dlp

YouTube updates its streaming format regularly. If extraction fails, upgrade yt-dlp:
```bash
python -m pip install -U yt-dlp
```
You can also verify your installed yt-dlp version and copy the update command anytime from the About (`ℹ️`) dialog in the app.

---

## 7. Troubleshooting

| Symptom | Cause | Solution |
|---|---|---|
| `FFmpeg was not found` banner | FFmpeg is missing from PATH | Install FFmpeg using `winget install Gyan.FFmpeg.Essentials` (Windows), `sudo apt install ffmpeg` (Linux), or `brew install ffmpeg` (macOS). |
| `Port 8000 is already in use` | Another program is listening on port 8000 | Set `PORT=8001` in your `.env` file. |
| `ORIGIN_NOT_ALLOWED` | Accessing via an unauthorized host/origin | Open directly at `http://127.0.0.1:8000` or `http://localhost:8000`. |
| Blank page at `127.0.0.1:8000` | Frontend was not built | Run `cd frontend && npm run build`. |
| Video has no sound | Missing FFmpeg during stream merge | Make sure FFmpeg is installed; check the About dialog to confirm it is detected. |

---

## 8. Responsible Use & Legal Notice

This project is a local interface for yt-dlp. Use it only for content you own, content in the public domain or under a licence that allows it, or where downloading is otherwise permitted. Downloading may violate YouTube's Terms of Service or copyright law in your country. You are responsible for how you use this software. The authors do not host, store or distribute any media, do not operate a download service, and are not affiliated with YouTube or Google.

---

## 9. License

This project is licensed under the [MIT License](LICENSE).

