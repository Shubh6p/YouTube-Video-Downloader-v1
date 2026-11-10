# YouTube Downloader — Build Plan and Documentation

*Local-first, open-source. React + TypeScript + Vite · FastAPI · yt-dlp · FFmpeg. Prepared 10 Nov 2026 for hand-off to an AI coding agent.*

## 0. Rules for the AI agent (read first)

1. Build **one phase at a time** (Section 7). Do not start phase N+1 until the **verification gate** of phase N passes. Commit after every passing phase.
2. If a command fails, **report the exact error text** (command, full message, OS, versions) before attempting a fix. Never hide, swallow or paraphrase errors. Fix the root cause, re-run the gate.
3. **Do not over-engineer.** Forbidden unless a later requirement forces it: Docker, Redis, Celery, databases, auth, cloud storage, microservices, bundled FFmpeg, cookie/login support, playlists.
4. **Never write your own YouTube extraction logic.** All extraction and downloading goes through yt-dlp, isolated in two files: `extractor.py` and `downloader.py`.
5. **Never trust the client.** Re-validate URLs and formats on the backend. The client never sends yt-dlp flags or format strings, only our own option IDs.
6. Never use `shell=True`. Always pass subprocess arguments as a list, and put `--` before the URL.
7. Use `pathlib.Path` everywhere. No hard-coded OS paths.
8. Never commit `.env`, downloads, logs, temp files, `node_modules`, `.venv`, or `dist` (unless intentionally released).
9. Every user-visible failure must have a **stable error code, a human message and a hint** (Section 5.2). A raw traceback must never reach the UI; it goes to `logs/app.log`.
10. Test only with videos the user is authorised to download (own uploads, public-domain or Creative Commons content such as the Blender Foundation open movies).

## 1. Product summary

A self-hosted web app. The user opens `http://127.0.0.1:8000`, pastes a YouTube URL, sees title, thumbnail, duration and **only the qualities that really exist**, picks one, watches live progress (speed, ETA, stage), can cancel, and then saves the finished file through the browser. Everything runs on the user's own computer and internet connection. No remote server, no cloud service.

**Non-goals for V1:** playlists, subtitles, login or cookies, history, queue UI, settings page, desktop packaging, `.exe` distribution, public hosting.

**Intended-use statement (put in README and UI footer):** *A local video downloader interface powered by yt-dlp, for content you are authorised to download or where downloading is otherwise permitted.* Do not market it as a way to download any video.

## 2. Locked technical decisions

| Topic | Decision | Reason |
| --- | --- | --- |
| Download execution | yt-dlp run as a **subprocess** (`sys.executable -m yt_dlp`) in a worker thread | Cancelling means killing one process tree (yt-dlp and its FFmpeg children). Hooks inside the Python API cannot interrupt an FFmpeg merge. |
| Metadata extraction | yt-dlp **Python API**, `download=False`, run off the event loop | Simple, returns structured data. |
| Concurrency | `ThreadPoolExecutor(MAX_CONCURRENT_DOWNLOADS)`; extra jobs wait as `queued` | No Redis or Celery. |
| Progress to browser | WebSocket that **pushes job snapshots every 500 ms when changed**, plus `GET /api/download/{id}` as polling fallback | Avoids cross-thread asyncio complexity and Windows event-loop quirks. |
| Format API | Backend returns its **own stable option IDs** (`best`, `1080`, `720`, `480`, `360`, `audio`) | Prevents flag injection and hides raw yt-dlp data. |
| Output | MP4 where possible (`-S res,ext:mp4:m4a`, `--merge-output-format mp4`); audio-only as MP3 | Maximum player compatibility. yt-dlp falls back to MKV if a stream cannot go into MP4; the filename is read from disk, never assumed. |
| URL handling | Parse, allow-list host, **extract the 11-char video ID, rebuild a canonical URL** | Drops `&list=`, `&t=` etc., prevents SSRF and option injection, avoids a giant regex. |
| Dev wiring | Vite proxy for `/api` and `/ws` to `127.0.0.1:8000` | No CORS needed. |
| Production | FastAPI serves `frontend/dist` | One command: `python run.py`. |
| yt-dlp install | `yt-dlp[default]` in requirements | The `default` extra pulls the optional components YouTube extraction increasingly needs. |

**Important YouTube reality check (agent must verify at build time):** recent yt-dlp releases may need an external **JavaScript runtime** (Deno is the recommended one; Node or Bun are alternatives) to solve YouTube player challenges. Without it you can see warnings and missing formats. Check the current yt-dlp README or wiki for the exact requirement, make `deps.py` detect `deno`, `node` and `bun` on PATH, show the result in diagnostics, and document the install in the README.

## 3. Repository structure

```
youtube-downloader/
├── frontend/
│   ├── public/favicon.svg
│   ├── src/
│   │   ├── components/ Header, UrlInput, VideoInfo, FormatSelector, DownloadButton,
│   │   │               DownloadProgress, ErrorMessage, ThemeToggle, DiagnosticsDialog, DependencyBanner
│   │   ├── hooks/      useDownloadProgress.ts, useTheme.ts
│   │   ├── state/      appReducer.ts   (explicit state machine)
│   │   ├── services/api.ts
│   │   ├── types/api.ts
│   │   ├── utils/      format.ts (bytes, duration, speed)
│   │   ├── styles/globals.css
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── index.html  package.json  tsconfig.json  vite.config.ts
├── backend/
│   ├── app/
│   │   ├── main.py            app factory, middleware, static serving
│   │   ├── config.py          settings from env
│   │   ├── api/ routes.py, websocket.py
│   │   ├── services/ extractor.py, downloader.py, jobs.py, deps.py
│   │   ├── models/schemas.py
│   │   ├── core/ errors.py, logging.py, security.py
│   │   └── utils/ urls.py, filename.py, procs.py
│   ├── tests/ test_api.py, test_validation.py, test_filename.py, test_formats.py,
│   │          test_jobs.py, test_errors.py, conftest.py
│   ├── requirements.txt  requirements-dev.txt  run.py
├── downloads/.gitkeep
├── scripts/ start-windows.bat, start-linux.sh, start-macos.sh
├── start.sh  start.bat        (thin wrappers around scripts/)
├── .github/workflows/ci.yml
├── .gitignore  .env.example  README.md  CONTRIBUTING.md  LICENSE
```

Runtime folders (git-ignored): `temp/<job_id>/`, `logs/app.log`.

## 4. Configuration (`.env.example`)

```
HOST=127.0.0.1
PORT=8000
DOWNLOAD_DIR=./downloads
TEMP_DIR=./temp
LOG_DIR=./logs
MAX_CONCURRENT_DOWNLOADS=2
FFMPEG_PATH=            # optional: full path to ffmpeg if not on PATH
OPEN_BROWSER=true       # open the UI automatically on start
LOG_LEVEL=INFO
```

- Use `pydantic-settings` (or `python-dotenv` plus a dataclass). Resolve all paths with `Path(...).expanduser().resolve()` and create the folders on start.
- If `HOST` is anything other than `127.0.0.1` or `localhost`, print a **loud warning** at startup: *You are exposing the downloader beyond this computer. Do not port-forward this app.*
- If the port is busy, exit with: `Port 8000 is already in use. Close the other program or set PORT in .env.`

## 5. Backend specification

### 5.1 URL validation (`utils/urls.py`)

One function, `parse_youtube_url(raw: str) -> ParsedUrl(video_id, canonical_url)`, raises `AppError('INVALID_URL')`. Rules in order:

1. Trim whitespace. Reject empty, longer than 2048 characters, or containing control characters or spaces inside.
2. If there is no scheme but it starts with `youtube.com/`, `www.`, `m.`, `music.` or `youtu.be/`, prepend `https://`.
3. Scheme must be `http` or `https`. Reject `file:`, `ftp:`, `javascript:`, `data:` and anything else.
4. Hostname (lower-cased) must **exactly equal** one of `youtube.com`, `www.youtube.com`, `m.youtube.com`, `music.youtube.com`, `youtu.be`. (Exact match defeats `youtube.com.evil.com`.) Reject userinfo (`user:pass@`) and non-default ports. IP addresses and `localhost` are rejected automatically.
5. Extract the ID: `youtu.be/<id>`, `/watch?v=<id>`, `/shorts/<id>`, `/live/<id>`, `/embed/<id>`, `/v/<id>`. ID must match `^[A-Za-z0-9_-]{11}$`.
6. A playlist-only URL (`/playlist?list=...` with no video) returns `PLAYLIST_NOT_SUPPORTED`.
7. Return `https://www.youtube.com/watch?v=<id>`. **Only this canonical URL is ever passed to yt-dlp.** Extra parameters (`list`, `t`, `si`, `feature`) are silently dropped.

The frontend may do a light check (non-empty, looks like a URL) for fast feedback but must not duplicate this logic.

### 5.2 Error model (`core/errors.py`)

One exception class, `AppError(code, message, hint=None, http_status=400)`. Every failing response has this shape:

```json
{ "error": { "code": "VIDEO_UNAVAILABLE", "message": "This video is unavailable or cannot be accessed.", "hint": "Check the link, or try again later.", "request_id": "a1b2c3" } }
```

A global handler converts unexpected exceptions into `SERVER_ERROR` (HTTP 500), logs the traceback with the `request_id`, and shows only the generic message.

| Code | HTTP | User message | Hint |
| --- | --- | --- | --- |
| `INVALID_URL` | 400 | Please enter a valid YouTube URL. | Supported: watch, youtu.be and Shorts links. |
| `PLAYLIST_NOT_SUPPORTED` | 400 | Playlist links are not supported yet. | Paste a link to a single video. |
| `VIDEO_UNAVAILABLE` | 404 | This video is unavailable or cannot be accessed. | It may be removed, private or region-locked. |
| `PRIVATE_OR_RESTRICTED` | 403 | This video cannot be accessed. | Private, members-only or age-restricted videos need a login, which this app does not support. |
| `BOT_CHECK` | 403 | YouTube asked for verification before serving this video. | Update yt-dlp, wait a while, or try another network. |
| `LIVE_NOT_SUPPORTED` | 422 | Live streams and premieres cannot be downloaded. | Try again after the stream has ended. |
| `NO_FORMAT_AVAILABLE` | 422 | The selected quality is not available for this video. | Choose another quality. |
| `EXTRACTION_ERROR` | 502 | Could not read this video from YouTube. | YouTube may have changed. Run: `python -m pip install -U yt-dlp` and restart. |
| `RATE_LIMITED` | 429 | YouTube is limiting requests. | Wait a few minutes and retry. |
| `NETWORK_ERROR` | 502 | The download was interrupted. | Check your internet connection and try again. |
| `FFMPEG_MISSING` | 503 | FFmpeg is required to merge video and audio. | Install FFmpeg and make sure it is on your PATH (see README). |
| `YTDLP_MISSING` | 503 | yt-dlp is not installed. | Run `pip install -r backend/requirements.txt`. |
| `DISK_FULL` | 507 | Not enough free disk space. | Free up space or change DOWNLOAD\_DIR. |
| `JOB_NOT_FOUND` | 404 | This download no longer exists. | Start it again. |
| `JOB_NOT_READY` | 409 | The file is not ready yet. | Wait until the download completes. |
| `CANCELLED` | 200 | Download cancelled. |  |
| `ORIGIN_NOT_ALLOWED` | 403 | Request blocked for security reasons. | Open the app at http://127.0.0.1:8000. |
| `SERVER_ERROR` | 500 | Something went wrong on the server. | See logs/app.log (reference: request\_id). |

**yt-dlp message to code mapping** (`map_ytdlp_error(text) -> AppError`, case-insensitive substring match, first hit wins, unit-tested with sample strings):

| Message contains | Code |
| --- | --- |
| `Sign in to confirm`, `not a bot` | `BOT_CHECK` |
| `Private video`, `members-only`, `Join this channel`, `confirm your age`, `age-restricted`, `Sign in to` | `PRIVATE_OR_RESTRICTED` |
| `Video unavailable`, `This video is not available`, `has been removed`, `does not exist`, `blocked it in your country`, `terminated` | `VIDEO_UNAVAILABLE` |
| `live event will begin`, `Premieres in`, `is live` | `LIVE_NOT_SUPPORTED` |
| `Requested format is not available` | `NO_FORMAT_AVAILABLE` |
| `HTTP Error 429`, `Too Many Requests` | `RATE_LIMITED` |
| `ffmpeg not found`, `ffprobe and ffmpeg not found`, `Postprocessing: ffmpeg` | `FFMPEG_MISSING` |
| `No space left on device`, `ENOSPC`, `Errno 28` | `DISK_FULL` |
| `getaddrinfo`, `Temporary failure in name resolution`, `timed out`, `Connection reset`, `Unable to download`, `IncompleteRead`, `urlopen error` | `NETWORK_ERROR` |
| `Unable to extract`, `Please report this issue`, `Unsupported URL` | `EXTRACTION_ERROR` |
| anything else | `EXTRACTION_ERROR` with the last `ERROR:` line logged (not shown) |

### 5.3 API contract

All bodies are JSON (`models/schemas.py`, Pydantic v2).

**`GET /api/health`** returns `{"status": "ok"}` exactly.

**`GET /api/diagnostics`** returns versions and dependency state for the About dialog and the red warning banner:

```json
{ "app_version": "1.0.0", "python": "3.12.4", "yt_dlp": "2026.xx.xx", "ffmpeg": {"available": true, "version": "7.0"},
  "js_runtime": {"available": true, "name": "deno"}, "download_dir_writable": true, "free_disk_bytes": 52000000000,
  "update_command": "python -m pip install -U yt-dlp" }
```

**`POST /api/video/info`** request `{"url": "..."}` returns:

```json
{ "id": "dQw4w9WgXcQ", "title": "Example", "thumbnail": "https://i.ytimg.com/...", "duration": 360, "uploader": "Channel",
  "formats": [ {"format_id": "best", "quality": "Best available (1080p)", "ext": "mp4", "has_video": true, "has_audio": true, "approx_size_bytes": 173000000},
               {"format_id": "720",  "quality": "720p", "ext": "mp4", "has_video": true, "has_audio": true, "approx_size_bytes": null},
               {"format_id": "audio", "quality": "Audio only (MP3)", "ext": "mp3", "has_video": false, "has_audio": true, "approx_size_bytes": null} ] }
```

**`POST /api/download`** request `{"url": "...", "format_id": "720"}` returns `{"job_id": "...", "status": "queued"}` immediately (HTTP 202). `format_id` must be one of `best|2160|1440|1080|720|480|360|audio` else `NO_FORMAT_AVAILABLE`.

**`GET /api/download/{job_id}`** returns the job snapshot (polling fallback).

**`POST /api/download/{job_id}/cancel`** returns the snapshot with `status: cancelled` (idempotent).

**`GET /api/download/{job_id}/file`** streams the finished file as an attachment. Only for `completed` jobs.

**`WS /ws/download/{job_id}`** sends the snapshot whenever it changes (checked every 500 ms) and closes when the job reaches a terminal state:

```json
{ "job_id": "abc", "status": "downloading", "stage": "Downloading video (1/2)", "progress": 67.4, "downloaded_bytes": 116000000, "total_bytes": 173000000,
  "speed_bps": 4400000, "speed": "4.2 MiB/s", "eta": 12, "filename": null, "error": null }
```

On failure `error` is the standard `{code, message, hint}` object. An unknown `job_id` closes the socket with code 4404 after sending the JobNotFound error.

### 5.4 Extractor (`services/extractor.py`)

- `get_video_info(url) -> VideoInfo`: call `canonical = parse_youtube_url(url)`, then `yt_dlp.YoutubeDL({'quiet': True, 'no_warnings': True, 'noplaylist': True, 'skip_download': True, 'ignoreconfig': True, 'socket_timeout': 30}).extract_info(canonical, download=False)`.
- Run it with `await run_in_threadpool(...)` (or `asyncio.to_thread`) so the event loop is never blocked.
- Catch `yt_dlp.utils.DownloadError` and pass `str(e)` to `map_ytdlp_error`. If `info.get('is_live')` is true, raise `LIVE_NOT_SUPPORTED`.
- Return only: `id`, `title`, `thumbnail`, `duration`, `uploader`, and the normalised option list. **Never return raw `formats`.**
- Cache results in a small in-memory dict (TTL 10 minutes, max 50 entries) to make "Get Video then Download" fast.
- `resolve_selection(url, selector) -> (stream_count, expected_bytes | None, height | None)`: same call with `format` and `format_sort` set. The returned `requested_formats` tells how many streams will be fetched (usually 2: video plus audio), their sizes (`filesize` or `filesize_approx`) and the resulting height. An unavailable selector raises `NO_FORMAT_AVAILABLE` here, **before any download starts**.

### 5.5 Format options and selectors

Build options from the formats yt-dlp returned. Bucket each video format (`vcodec != 'none'`, has `height`) to the nearest standard rung (2160, 1440, 1080, 720, 480, 360; within about 10 percent). Show a rung only if at least one format falls in it, so **only real qualities appear**. Always show `best` (labelled with the real maximum height). Show `audio` only if an audio stream exists. Videos with only 240p or 144p still get `best`.

| `format_id` | yt-dlp `-f` | extras |
| --- | --- | --- |
| `best` | `bv*+ba/b` | `-S res,ext:mp4:m4a` |
| `1080` / `720` / `480` / `360` (also 1440, 2160) | `bv*[height<=H]+ba/b[height<=H]` | `-S res,ext:mp4:m4a` |
| `audio` | `ba/b` | `-x --audio-format mp3 --audio-quality 0` |

The mapping lives in one dict in `downloader.py`. The user can never inject a selector. Do not assume that 720p equals one MP4: separate video and audio streams are the normal case, and FFmpeg merges them.

### 5.6 Downloader (`services/downloader.py`)

Command (list form, never a shell string):

```python
cmd = [sys.executable, '-m', 'yt_dlp', '--ignore-config', '--no-playlist', '--newline', '--no-colors', '--progress',
       '--retries', '5', '--fragment-retries', '5', '--socket-timeout', '30', '--concurrent-fragments', '4', '--no-mtime',
       '-P', str(temp_dir), '-o', '%(id)s.%(ext)s',        # safe name on disk; we rename later
       '-f', selector, '-S', 'res,ext:mp4:m4a', '--merge-output-format', 'mp4',
       '--progress-template', 'download:PROG|%(progress.status)s|%(progress.downloaded_bytes)s|%(progress.total_bytes)s|%(progress.total_bytes_estimate)s|%(progress.speed)s|%(progress.eta)s|%(info.format_id)s',
       '--progress-template', 'postprocess:POST|%(progress.status)s|%(progress.postprocessor)s',
       '--', canonical_url]
if ffmpeg_path: cmd[3:3] = ['--ffmpeg-location', ffmpeg_path]
```

Start it with `subprocess.Popen(cmd, stdout=PIPE, stderr=STDOUT, text=True, encoding='utf-8', errors='replace', bufsize=1, env={**os.environ, 'PYTHONUTF8': '1', 'PYTHONIOENCODING': 'utf-8'}, **new_process_group_kwargs)` and read it line by line in the worker thread. The UTF-8 settings prevent crashes on Windows with non-English titles.

**Line parsing** (`NA` means missing, convert to `None`):

- `PROG|downloading|...` updates bytes, speed, ETA and the current stream ID. A change of `format_id` means the next stream started.
- `PROG|finished|...` marks that stream done.
- `POST|started|Merger` (also `ExtractAudio`, `VideoRemuxer`, `FFmpegMetadata`) sets status `processing`, stage `Merging video and audio...` and progress holds at 99.
- Lines starting with `ERROR:` are kept; `WARNING:` lines are logged only.

**Overall progress.** Use the pre-flight result: if every stream size is known, `progress = (finished_streams_bytes + current_downloaded) / expected_bytes * 100`. Otherwise `progress = (finished_streams + current_fraction) / stream_count * 100`. Clamp to 0-99 while downloading and processing. **Only `completed` sets 100.** This makes the UI honest: it never shows 100 percent and then "processing". Stage labels: `Preparing...`, `Downloading video (1/2)`, `Downloading audio (2/2)`, `Merging video and audio...`, `Finalizing...`.

**Worker procedure** (`run_job(job)`), all inside `try/finally`:

1. If the job was cancelled while queued, stop. Set `downloading`, stage `Preparing...`.
2. Check dependencies (`ffmpeg` needed for every selector except possibly audio-only without conversion; we convert to MP3, so always) and free disk space (`expected_bytes * 1.3`, or 2 GB if unknown). Raise `FFMPEG_MISSING` or `DISK_FULL` with a clear message.
3. Pre-flight `resolve_selection` (fails fast on `NO_FORMAT_AVAILABLE`).
4. Create `temp/<job_id>/`, run the command, parse output.
5. On exit code 0: find the result by globbing the temp folder for the largest file with extension `mp4 mkv webm m4a mp3 opus`, ignoring `.part`, `.ytdl`, `.temp`, `.f*`. If none is found, raise `EXTRACTION_ERROR`.
6. Build the final name with `sanitize_filename(title) + ' [' + video_id + '].' + ext`, move it into `DOWNLOAD_DIR` (add `  (2) ` if it exists), set `completed`, `progress=100`, `completed_at`.
7. On non-zero exit code: if the job is `cancelled`, do nothing; else raise `map_ytdlp_error(collected_error_lines)` and set `failed`.
8. `finally`: `shutil.rmtree(temp/<job_id>, ignore_errors=True)`. Temp files must never be left behind.

### 5.7 Job manager (`services/jobs.py`)

In-memory, protected by a `threading.Lock`. A job has: `job_id` (`secrets.token_urlsafe(8)`), `url`, `video_id`, `title`, `format_id`, `status`, `stage`, `progress`, `downloaded_bytes`, `total_bytes`, `speed_bps`, `eta`, `filename`, `file_path` (**internal, never serialised**), `error`, `created_at`, `completed_at`, `process` (internal). Statuses: `queued`, `downloading`, `processing`, `completed`, `failed`, `cancelled`.

Methods: `create(url, format_id)`, `get(id)`, `update(id, **fields)`, `snapshot(id)` (public fields only), `cancel(id)`. Executor: `ThreadPoolExecutor(max_workers=MAX_CONCURRENT_DOWNLOADS)`. Keep the 100 most recent finished jobs, evict older ones. On startup delete orphaned `temp/*` folders left by a crash.

### 5.8 Cancellation (`utils/procs.py`)

`cancel(job_id)`: set status `cancelled` **first** (so the worker knows the non-zero exit is expected), then kill the **whole process tree**:

- POSIX: start with `start_new_session=True`; kill with `os.killpg(proc.pid, signal.SIGTERM)`, wait 3 s, then `SIGKILL`.
- Windows: start with `creationflags=subprocess.CREATE_NEW_PROCESS_GROUP`; kill with `subprocess.run(['taskkill', '/PID', str(pid), '/T', '/F'])`.

Then the worker's `finally` removes `temp/<job_id>/`, including `.part`, `.ytdl` and `.f137.mp4` leftovers. Cancelling a `queued` job just flips the status. Cancelling a `completed`, `failed` or `cancelled` job is a harmless no-op that returns the snapshot.

### 5.9 File delivery and filenames

- `utils/filename.py::sanitize_filename(name, max_len=150)`: Unicode-normalise (NFKC), remove `<>:"/\|?*` and control characters, collapse whitespace, strip trailing dots and spaces, replace Windows reserved names (`CON`, `PRN`, `AUX`, `NUL`, `COM1-9`, `LPT1-9`), fall back to `video` if empty, truncate on a character boundary. Example: `My Video: Episode 1?.mp4` becomes `My Video Episode 1.mp4`. This is the only place filenames are cleaned.
- `GET /api/download/{job_id}/file`: look the job up, require `completed`, take `file_path` from the job record only, `resolve()` it and verify `is_relative_to(DOWNLOAD_DIR.resolve())`, and return `FileResponse(path, filename=job.filename, media_type=...)`. No path, filename or ID from the client is ever joined to a directory.
- Known trade-off to document: the file is saved in `DOWNLOAD_DIR` and then the browser saves a second copy. Provide `FILE_RETENTION_HOURS` (default 0 = keep) as a V2 option.

### 5.10 Security (local does not mean safe)

1. Bind to `127.0.0.1`.
2. **Host-header check** (`TrustedHostMiddleware`, allowed: `127.0.0.1`, `localhost`) blocks DNS-rebinding attacks.
3. **Origin check** on every `POST` and on WebSocket upgrades: allow only `http://127.0.0.1:<PORT>`, `http://localhost:<PORT>` and, in dev, `http://localhost:5173`. Otherwise `ORIGIN_NOT_ALLOWED`. This stops a random website you visit from silently triggering downloads on your machine.
4. No wildcard CORS. In dev use the Vite proxy.
5. URL canonicalisation (5.1), format allow-list (5.5), list-form subprocess with `--`, `--ignore-config` (a user's yt-dlp.conf cannot change behaviour).
6. Request body size limit (small JSON only).
7. No secrets, cookies or tokens anywhere. Log only job ID, video ID and error codes, never full URLs with query strings.

### 5.11 Dependency checks (`services/deps.py`)

On startup and for `/api/diagnostics`:

- Python version is 3.10 or newer, else print a clear message and exit.
- yt-dlp: `import yt_dlp; yt_dlp.version.__version__`. Missing: log `YTDLP_MISSING` and the install command.
- FFmpeg: `shutil.which('ffmpeg')` (or `FFMPEG_PATH`), then `ffmpeg -version` with a 5 s timeout, parse the first line.
- JS runtime: `shutil.which` for `deno`, `node`, `bun`.
- Download dir writable (create and delete a probe file) and free disk space.

Startup **prints a readable summary** and does not crash on missing FFmpeg. The server still starts so the UI can display a red banner: *FFmpeg was not found. Please install FFmpeg and make sure it is available in your system PATH.* Downloads then fail fast with `FFMPEG_MISSING`.

```
YouTube Downloader 1.0.0
  Python 3.12.4 ... OK     yt-dlp 2026.x ... OK     FFmpeg 7.0 ... OK     JS runtime: deno ... OK
  Open http://127.0.0.1:8000
```

### 5.12 Logging (`core/logging.py`)

`RotatingFileHandler` (`logs/app.log`, 2 MB x 3 files) plus console. Format `%(asctime)s %(levelname)s %(message)s`. Log: job created, started, processing, completed, cancelled, failed (code), dependency summary, startup config (never secrets). Full tracebacks only at ERROR level with the `request_id`.

## 6. Frontend specification

### 6.1 Explicit state machine (`state/appReducer.ts`)

Use `useReducer`. One `status` field, never a pile of booleans.

```
IDLE -> VALIDATING_URL -> FETCHING_INFO -> SHOWING_FORMATS -> READY -> DOWNLOADING -> PROCESSING -> COMPLETED
                 \-> error states (from any step): INVALID_URL, VIDEO_UNAVAILABLE, EXTRACTION_ERROR,
                     NO_FORMAT_AVAILABLE, DOWNLOAD_ERROR, SERVER_ERROR            (+ CANCELLED)
```

| From | Event | To |
| --- | --- | --- |
| IDLE / any error / COMPLETED | user submits URL | VALIDATING\_URL (light check) then FETCHING\_INFO |
| FETCHING\_INFO | info OK | SHOWING\_FORMATS, then READY once an option is selected (preselect `best`) |
| FETCHING\_INFO | API error | error state mapped from `error.code` |
| READY | click Download | DOWNLOADING (job created) |
| DOWNLOADING | snapshot `processing` | PROCESSING |
| DOWNLOADING / PROCESSING | snapshot `completed` | COMPLETED |
| DOWNLOADING / PROCESSING | snapshot `failed` | DOWNLOAD\_ERROR (message from `error`) |
| DOWNLOADING / PROCESSING | click Cancel | CANCELLED (after the cancel API returns) |
| any error | user edits URL or clicks Try again | IDLE or READY |

Map backend codes to states: `INVALID_URL`, `PLAYLIST_NOT_SUPPORTED` to INVALID\_URL; `VIDEO_UNAVAILABLE`, `PRIVATE_OR_RESTRICTED`, `LIVE_NOT_SUPPORTED`, `BOT_CHECK` to VIDEO\_UNAVAILABLE; `NO_FORMAT_AVAILABLE` to NO\_FORMAT\_AVAILABLE; `EXTRACTION_ERROR`, `RATE_LIMITED` to EXTRACTION\_ERROR; `NETWORK_ERROR`, `FFMPEG_MISSING`, `DISK_FULL` to DOWNLOAD\_ERROR; everything else to SERVER\_ERROR. Always display the backend `message` **and** `hint`.

### 6.2 Components

`Header` (app name, About button, ThemeToggle), `DependencyBanner` (red banner if `/api/diagnostics` says FFmpeg or yt-dlp is missing, with the install hint), `UrlInput` (labelled input, Enter submits, paste-friendly, Get Video button with loading spinner), `VideoInfo` (thumbnail, title, duration `mm:ss` or `h:mm:ss`, uploader), `FormatSelector` (radio group or select built only from `formats`, preselects `best`), `DownloadButton`, `DownloadProgress` (progress bar, percent, stage label, speed, `downloaded / total`, ETA, Cancel button, completed card with **Save file** link to `/api/download/{id}/file`), `ErrorMessage` (message, hint, Try again), `DiagnosticsDialog` (versions, update command with a copy button). `App.tsx` only composes these. No component calls `fetch` directly.

### 6.3 API client (`services/api.ts`)

Functions: `getVideoInfo(url)`, `startDownload(url, formatId)`, `getDownloadStatus(jobId)`, `cancelDownload(jobId)`, `downloadFileUrl(jobId)`, `getDiagnostics()`. One private `request<T>()` wrapper that:

- sends JSON, parses the standard error body into `ApiError(code, message, hint)`;
- converts a network failure (`TypeError: Failed to fetch`) into `ApiError('SERVER_ERROR', 'Cannot reach the local server.', 'Is python run.py still running?')`;
- handles non-JSON error bodies (proxy errors) without throwing a parse error.

`types/api.ts` mirrors the Pydantic schemas: `VideoInfo`, `VideoFormat`, `DownloadJob` (adds `stage`, `downloaded_bytes`, `total_bytes`, `speed_bps`, `error?: {code, message, hint}`), `ApiErrorBody`, `Diagnostics`.

### 6.4 Progress hook (`hooks/useDownloadProgress.ts`)

1. Open `new WebSocket((location.protocol === 'https:' ? 'wss://' : 'ws://') + location.host + '/ws/download/' + jobId)`.
2. On each message, dispatch the snapshot. On terminal status (`completed`, `failed`, `cancelled`), close the socket.
3. If the socket errors or closes early while the job is still active, retry up to 3 times (1 s, 2 s, 4 s). After that **fall back to polling** `getDownloadStatus` every 1 s. The user must never see a frozen bar just because a WebSocket failed.
4. Always close the socket and clear timers on unmount or when `jobId` changes.

### 6.5 Dev server (`vite.config.ts`)

```ts
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': { target: 'http://127.0.0.1:8000', changeOrigin: false },
      '/ws':  { target: 'ws://127.0.0.1:8000', ws: true }
    }
  }
})
```

Because the browser talks to `localhost:5173` and Vite forwards the request, the backend must accept the dev Origin `http://localhost:5173` (Section 5.10). If you see `ORIGIN_NOT_ALLOWED` in dev, that is the first thing to check.

### 6.6 UX, theme, accessibility

- Layout: one centred column (max width about 640 px), generous spacing, no dashboard look. Works from 320 px up. Touch targets at least 44 px.
- Theme: Light, Dark, System. Set `document.documentElement.dataset.theme`; store under localStorage key `yt-theme`; wrap storage in try/catch; an inline script in `index.html` applies the theme **before first paint** to avoid a flash. Colours are CSS variables; support `prefers-color-scheme` for System.
- Accessibility: every input has a `<label>`; visible `:focus-visible` outlines; buttons are real `<button>` elements; progress bar uses `role="progressbar"` with `aria-valuenow/min/max` and a text label; status and error areas use `aria-live="polite"` (`assertive` for errors); contrast at least 4.5:1; state is never colour-only (icons plus text for success, error, cancelled); respect `prefers-reduced-motion`.
- Loading states: spinner on Get Video, skeleton for the info card, disabled Download while a job is active.
- Footer: the intended-use statement and a link to the About dialog.

## 7. Build phases with verification gates

The agent follows this order. **Do not skip a gate.** If a gate fails, stop, report the exact error, fix, re-run.

| # | Build | Gate (all must pass) |
| --- | --- | --- |
| 1 | Repo, folders, `.gitignore`, `LICENSE` (MIT unless the owner says otherwise), `.env.example`, `requirements.txt` (`fastapi`, `uvicorn[standard]`, `pydantic`, `pydantic-settings`, `yt-dlp[default]`), dev requirements (`pytest`, `httpx`), Vite React-TS scaffold. | `pip install -r backend/requirements.txt` succeeds; `npm install && npm run dev` serves a page; `npm run build` succeeds. |
| 2 | `config.py`, logging, app factory, `GET /api/health`, `run.py` (prints dependency summary, opens browser). | `python run.py` starts; `curl http://127.0.0.1:8000/api/health` returns exactly `{"status":"ok"}`; `logs/app.log` exists. |
| 3 | `utils/urls.py`, `core/errors.py`, global handler. | `pytest backend/tests/test_validation.py` passes (table in Section 8). |
| 4 | `deps.py`, `/api/diagnostics`, `extractor.get_video_info`, `POST /api/video/info`. **CLI smoke test first:** `python -m yt_dlp -F <authorised URL>` must work on this machine before any extraction code is debugged. | Valid URL returns title, thumbnail, duration and the option list; invalid URL returns `INVALID_URL`; private or removed video returns the mapped code; no raw `formats` in the response. |
| 5 | Frontend: `api.ts`, types, reducer, UrlInput, VideoInfo, FormatSelector, ErrorMessage, Vite proxy. | In the browser: paste URL, Get Video shows the card and only real qualities; every error shows message plus hint; no console errors. |
| 6 | `jobs.py`, `POST /api/download` (202, returns immediately), `GET /api/download/{id}`, worker skeleton (fake sleep runner). | Job goes `queued`, `downloading`, `completed` with a fake runner; request returns in under 200 ms; with `MAX_CONCURRENT_DOWNLOADS=2` the third job stays `queued`. |
| 7 | Real `downloader.py`: command builder, subprocess, line parser, temp folder, final move, sanitised name. **Start with 360p** (usually one combined stream) to prove the pipeline. | A real 360p download produces a playable file in `downloads/`; `temp/<job_id>` is gone afterwards. |
| 8 | FFmpeg path: pre-flight `resolve_selection`, 720p and 1080p merges, MP3 audio-only, disk and FFmpeg checks. | 720p and 1080p files are playable **with sound** (check with `ffprobe`: one video and one audio stream); audio-only gives a playable MP3; unplug FFmpeg (rename it or break PATH) and confirm `FFMPEG_MISSING` appears with the install hint rather than a traceback. |
| 9 | WebSocket endpoint and `useDownloadProgress` with fallback; `DownloadProgress` component; stage labels; honest 99 then 100 behaviour. | Bar moves smoothly; speed, ETA and sizes update; the bar never shows 100 before `completed`; killing the WebSocket (DevTools offline for 3 s) falls back to polling. |
| 10 | `GET /api/download/{id}/file`, path-containment check, Save file link. | Browser downloads the file with the right name; unknown job gives `JOB_NOT_FOUND`; non-completed job gives `JOB_NOT_READY`; tampered ID or path attempts never leak files. |
| 11 | Cancellation: process-tree kill on Windows and POSIX, status handling, temp cleanup, Cancel button. | Cancel mid-download: status becomes `cancelled` within 3 s, no `yt-dlp` or `ffmpeg` process remains (check Task Manager or `ps`), `temp/` has no leftovers, no `.part` files. Cancel during the merge step also works. Cancel on a queued job works. |
| 12 | Error-handling sweep (Section 9 table) and security middleware (Host and Origin checks). | Every row of the manual error matrix (Section 8.4) shows the expected message. A POST with `Origin: https://evil.example` is rejected with `ORIGIN_NOT_ALLOWED`. |
| 13 | Polish: theme toggle, responsive layout, accessibility pass, favicon, About dialog, empty and loading states. | Lighthouse accessibility score 90 or higher; keyboard-only run-through works; mobile width 360 px has no horizontal scroll. |
| 14 | Production serving: `npm run build`, FastAPI mounts `frontend/dist` with SPA fallback (API and `/ws` routes take priority); friendly page if `dist` is missing; start scripts. | `python run.py` alone serves the UI at `http://127.0.0.1:8000`; refreshing a deep link works; scripts work on each OS. |
| 15 | Docs, CI, fresh-machine test. | A clean VM or container-free fresh folder: clone, follow README only, download an authorised video. All tests green in CI. |

**Start scripts** (`scripts/*`; root `start.sh` and `start.bat` just call them) must: check Python 3.10+ and Node, create `.venv` if missing, `pip install -r backend/requirements.txt`, `npm ci` and `npm run build` if `frontend/dist` is missing, check FFmpeg and print the install command when absent, then `python backend/run.py`. Each prerequisite failure prints one clear line, for example `Python 3.10 or newer is required. Download it from https://www.python.org/downloads/` and pauses (`pause` on Windows) so the window does not vanish.

## 8. Testing

### 8.1 Backend (pytest, no network, no real YouTube)

Use a `FakeRunner` and monkeypatched `extractor` so tests never touch yt-dlp or the internet. `conftest.py` provides a `TestClient`, a temp `DOWNLOAD_DIR` and `TEMP_DIR`.

| File | Cases |
| --- | --- |
| `test_validation.py` | Accepts: `https://www.youtube.com/watch?v=dQw4w9WgXcQ`, with `&list=...&t=30s`, `https://youtu.be/dQw4w9WgXcQ?si=x`, `/shorts/ID`, `/live/ID`, `m.youtube.com`, no scheme `youtube.com/watch?v=ID`. Rejects: empty, 3000 characters, `file:///etc/passwd`, `http://localhost/x`, `http://127.0.0.1/watch?v=ID`, `https://youtube.com.evil.com/watch?v=ID`, `https://user:pw@youtube.com/watch?v=ID`, `javascript:alert(1)`, `https://www.youtube.com/watch?v=short`, a playlist-only URL, a URL beginning with `-`. All valid ones canonicalise to the same `watch?v=` form. |
| `test_filename.py` | `My Video: Episode 1?.mp4` is safe; `CON`, `nul.txt`, trailing dots, 400-character titles, emoji and CJK titles, empty result falls back to `video`, path separators and `..` removed. |
| `test_formats.py` | Built from fixture format lists: all rungs; only 480 and 360; audio-only video; 1080 as separate streams; Shorts (vertical); a video with only 144p still gets `best`. Selector dict is exactly as in 5.5. |
| `test_errors.py` | Each yt-dlp sample string maps to the expected code (Section 5.2); unknown string maps to `EXTRACTION_ERROR`. |
| `test_jobs.py` | Create returns `queued`; status transitions; concurrency limit; cancel while queued; cancel while running (fake process); cancel is idempotent; temp folder removed on success, failure and cancel; `file_path` never in snapshot. |
| `test_api.py` | Health body exact; invalid JSON, missing fields, unknown `format_id` give 4xx with the standard error shape; `/file` for unknown, not-ready and completed jobs; path traversal attempts; foreign `Origin` and `Host` rejected; unexpected exception returns `SERVER_ERROR` with no traceback in the body; WebSocket sends snapshots and closes on terminal status. |
| progress parser | Feed recorded stdout lines (including `NA` values and a two-stream download) and assert progress is monotonic, below 100 until completion. |

### 8.2 Frontend (Vitest, optional but recommended)

Reducer transitions, `format.ts` helpers (bytes, duration, speed, ETA), and `api.ts` error parsing with a mocked `fetch`.

### 8.3 CI (`.github/workflows/ci.yml`)

Matrix `ubuntu-latest`, `windows-latest`, `macos-latest`; Python 3.10 and 3.12; Node 20. Steps: install backend requirements, `pytest`, `npm ci`, `npm run build`, `npx tsc --noEmit`. No real downloads in CI.

### 8.4 Manual error matrix (run before release, with authorised or public test content)

| Scenario | Expected result |
| --- | --- |
| Empty input | Inline message, no request sent |
| `hello world` | `INVALID_URL` message |
| `https://example.com/video` | `INVALID_URL` |
| Playlist-only URL | `PLAYLIST_NOT_SUPPORTED` |
| Removed or non-existent video ID | `VIDEO_UNAVAILABLE` |
| Private video | `PRIVATE_OR_RESTRICTED` |
| Currently live stream | `LIVE_NOT_SUPPORTED` |
| Backend stopped, click Get Video | `Cannot reach the local server` message |
| FFmpeg removed from PATH | Red banner and `FFMPEG_MISSING` on download |
| Wi-Fi off mid-download | `NETWORK_ERROR` after retries, temp cleaned |
| Cancel at 30 percent | `cancelled`, no processes, no partial files |
| Disk nearly full (small tmp volume) | `DISK_FULL` before the download starts |
| Two downloads, limit 1 | Second shows `queued` then runs |
| Close the browser tab mid-download | Job continues; reopening the page does not break the server |

## 9. Error and troubleshooting playbook

The agent uses this table while building. The same content (user-facing parts) goes into the README Troubleshooting section.

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| `'python' is not recognized` (Windows) | Python not on PATH | Reinstall from python.org and tick **Add python.exe to PATH**, or use `py -3` |
| PowerShell blocks `Activate.ps1` | Execution policy | `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`, then activate; or use `cmd` and `.venv\Scripts\activate.bat` |
| `'npm' is not recognized` | Node.js missing | Install Node.js 20 LTS |
| `FFmpeg was not found` | Not installed or not on PATH | Windows: `winget install Gyan.FFmpeg` and reopen the terminal; macOS: `brew install ffmpeg`; Debian or Ubuntu: `sudo apt install ffmpeg`; Fedora: `sudo dnf install ffmpeg`; or set `FFMPEG_PATH` |
| `Port 8000 is already in use` | Another program | Set `PORT=8001` in `.env` |
| `No supported WebSocket library detected` | Uvicorn installed without extras | `pip install "uvicorn[standard]"` (it is in requirements) |
| WebSocket closes immediately in dev | Vite proxy lacks `ws: true` or Origin rejected | Fix `vite.config.ts` (6.5), allow `http://localhost:5173` |
| `ORIGIN_NOT_ALLOWED` | Opened via LAN IP or another host name | Use `http://127.0.0.1:8000` |
| Blank page at `127.0.0.1:8000` | `frontend/dist` missing | `cd frontend && npm run build` |
| `Unable to extract ...`, `Please report this issue` | YouTube changed, old yt-dlp | `python -m pip install -U yt-dlp`, restart |
| Warning about a JavaScript runtime, or fewer formats than expected | No JS runtime for YouTube challenges | Install Deno (or Node or Bun) per the yt-dlp docs; check the About dialog |
| `Sign in to confirm you're not a bot` | YouTube verification, rate or IP reputation | Update yt-dlp, wait, try another network. Cookies are intentionally out of scope for V1 |
| `HTTP Error 429` | Too many requests | Wait several minutes, reduce concurrent downloads |
| `Requested format is not available` | Quality does not exist for this video | Pick another option; if every option fails, update yt-dlp |
| Video has no sound | Merge skipped or a video-only stream chosen | Check selector uses `+ba`, check FFmpeg, inspect with `ffprobe` |
| `.part` or `.ytdl` files remain | Process not killed or cleanup skipped | Verify process-tree kill (5.8) and the `finally` block (5.6), add startup sweep |
| Garbled characters or `UnicodeEncodeError` on Windows | Console encoding | `PYTHONUTF8=1` and `encoding='utf-8'` in Popen (already specified) |
| `PermissionError` on the downloads folder | Folder is read-only or locked | Choose another `DOWNLOAD_DIR` |
| Tests pass locally but fail in CI on Windows | Path separators or file locks | Use `pathlib`, close files before deleting, avoid string paths |
| Progress jumps back or shows over 100 | Per-stream bytes treated as total | Use the overall-progress formula (5.6) and clamp |

**Agent reporting format when something fails:** `Phase N / step / command / exact error output / OS and versions / what I changed / result of re-running the gate`.

## 10. Documentation deliverables

**README.md** (comprehensive, tested on a fresh machine), sections in this order: Project description with the intended-use statement; Features; Screenshots (light and dark, desktop and mobile); Architecture (diagram from Section 1 of the original plan, plus the local-only security boundary); Requirements (Python 3.10+, Node 20+, FFmpeg, optional JS runtime); Installation for **Windows**, **Linux**, **macOS** (clone, venv, `pip install`, `npm install`, `npm run build`, `python run.py`, open the URL; platform-specific FFmpeg commands from Section 9); One-command start (`start.sh` or `start.bat`); Configuration (`.env` table); Development mode (two terminals: `python run.py` and `npm run dev`, open `localhost:5173`); Updating yt-dlp (`python -m pip install -U yt-dlp`, with an explanation that YouTube changes break old versions); Troubleshooting (Section 9, user-facing rows); Project structure; API overview (endpoints, example requests, error format and code list); Testing (`pytest`, `npm test`); Security notes (why 127.0.0.1, never port-forward, what the Host and Origin checks do); Known limitations (no playlists, no login-only videos, no live streams, duplicate file copy, ffmpeg not bundled); Contributing; License; **Legal / Responsible Use**.

**Legal / Responsible Use text (use as written):** *This project is a local interface for yt-dlp. Use it only for content you own, content in the public domain or under a licence that allows it, or where downloading is otherwise permitted. Downloading may violate YouTube's Terms of Service or copyright law in your country. You are responsible for how you use this software. The authors do not host, store or distribute any media, do not operate a download service, and are not affiliated with YouTube or Google.*

**CONTRIBUTING.md:** how to set up dev, run tests, coding style (`ruff` or `black` for Python, `eslint` and `prettier` for TS), branch and commit conventions, the rule that new features stay within scope, and how to report a bug (attach the `request_id`, yt-dlp version, OS, and the relevant `logs/app.log` lines with URLs removed).

**`.gitignore` (minimum):** `node_modules/`, `.venv/`, `__pycache__/`, `*.pyc`, `.env`, `downloads/*` with `!downloads/.gitkeep`, `temp/`, `logs/`, `dist/`, `build/`, `.pytest_cache/`, `.DS_Store`.

## 11. Definition of done

The project is complete only when **every** box is true on a fresh machine for each of Windows 10/11, Linux and macOS:

- [ ] `git clone`, follow README only, app starts with `python run.py` and opens at `http://127.0.0.1:8000`
- [ ] `/api/health` returns `{"status":"ok"}`; About dialog shows Python, yt-dlp, FFmpeg and JS runtime versions
- [ ] Pasting each supported URL style loads metadata; only real qualities are listed; extra URL parameters are ignored
- [ ] 360p, 720p, 1080p (where available) and audio-only all download, play, and **have sound**
- [ ] Progress shows speed, size, ETA and stage; never reaches 100 before completion; WebSocket failure falls back to polling
- [ ] Save file delivers the correct, safely named file; no arbitrary path can be fetched
- [ ] Cancel kills yt-dlp and FFmpeg, leaves no partial or temp files
- [ ] Every row of the manual error matrix gives the specified message; no traceback ever reaches the UI
- [ ] Missing FFmpeg is reported clearly at startup and in the UI
- [ ] Binds to `127.0.0.1`; foreign Host or Origin is rejected; warning printed if HOST is changed
- [ ] Dark, light and system themes persist; keyboard-only use works; mobile layout works
- [ ] `pytest` and frontend build pass locally and in CI on all three OSes
- [ ] No `.env`, downloads, logs, temp files, `node_modules` or `.venv` in Git history
- [ ] README, CONTRIBUTING, LICENSE, `.env.example` present and accurate

## 12. Backlog (only after V1 is stable)

**V2:** audio format choice, download history, retry failed downloads, queue view, settings page, download folder choice, auto-clean of old files (`FILE_RETENTION_HOURS`), better ETA smoothing. **V3:** playlists, subtitles, advanced format picker, desktop packaging, one-click launcher, tray icon, bundled FFmpeg (only after checking licence and redistribution requirements), optional cookie support (only with a dedicated security design).

**Maintenance reality:** YouTube changes regularly. Expect to bump yt-dlp periodically. Keep it isolated in two files, keep the error mapping tested, and keep the About dialog showing the installed version so bug reports are easy to triage.
