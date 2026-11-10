"""Download execution service using yt-dlp subprocess per specifications 5.5 and 5.6."""

import logging
import os
from pathlib import Path
import shutil
import subprocess
import sys
from typing import Optional, Dict

from app.config import settings
from app.core.errors import make_app_error, map_ytdlp_error
from app.services.jobs import JobRecord, job_manager
from app.services.deps import get_ffmpeg_version, find_ffmpeg_binary, check_download_dir
from app.utils.filename import sanitize_filename
from app.utils.procs import get_subprocess_creation_flags

logger = logging.getLogger(__name__)

# yt-dlp format selector mappings per specification 5.5
FORMAT_SELECTORS: Dict[str, str] = {
    "best": "bv*+ba/b",
    "2160": "bv*[height<=2160]+ba/b[height<=2160]",
    "1440": "bv*[height<=1440]+ba/b[height<=1440]",
    "1080": "bv*[height<=1080]+ba/b[height<=1080]",
    "720": "bv*[height<=720]+ba/b[height<=720]",
    "480": "bv*[height<=480]+ba/b[height<=480]",
    "360": "bv*[height<=360]+ba/b[height<=360]",
    "audio": "ba/b",
}


def build_ytdlp_command(
    temp_dir: Path,
    canonical_url: str,
    format_id: str,
    ffmpeg_location: Optional[str] = None,
) -> list:
    """Build sanitized yt-dlp argument list per specification 5.6."""
    selector = FORMAT_SELECTORS.get(format_id, "bv*+ba/b")

    cmd = [
        sys.executable,
        "-m",
        "yt_dlp",
        "--ignore-config",
        "--no-playlist",
        "--newline",
        "--no-colors",
        "--progress",
        "--retries",
        "5",
        "--fragment-retries",
        "5",
        "--socket-timeout",
        "30",
        "--concurrent-fragments",
        "4",
        "--no-mtime",
        "-P",
        str(temp_dir),
        "-o",
        "%(id)s.%(ext)s",
    ]

    # Format-specific flags
    if format_id == "audio":
        cmd.extend([
            "-f", selector,
            "-x",
            "--audio-format", "mp3",
            "--audio-quality", "0",
        ])
    else:
        cmd.extend([
            "-f", selector,
            "-S", "res,ext:mp4:m4a",
            "--merge-output-format", "mp4",
        ])

    # Progress templates
    cmd.extend([
        "--progress-template",
        "download:PROG|%(progress.status)s|%(progress.downloaded_bytes)s|%(progress.total_bytes)s|%(progress.total_bytes_estimate)s|%(progress.speed)s|%(progress.eta)s|%(info.format_id)s",
        "--progress-template",
        "postprocess:POST|%(progress.status)s|%(progress.postprocessor)s",
    ])

    # Pass ffmpeg binary location or its parent directory
    loc = ffmpeg_location or find_ffmpeg_binary()
    if loc:
        cmd.insert(3, "--ffmpeg-location")
        cmd.insert(4, loc)

    # Double dash to terminate options before URL
    cmd.extend(["--", canonical_url])
    return cmd


def run_job(job: JobRecord) -> None:
    """Worker procedure for executing a download job."""
    if job.status == "cancelled":
        return

    job.status = "downloading"
    job.stage = "Preparing..."

    # Check free disk space
    disk = check_download_dir()
    if not disk["writable"] or disk["free_bytes"] < 50 * 1024 * 1024:
        err = make_app_error("DISK_FULL")
        job.status = "failed"
        job.error = err
        return

    # Check ffmpeg requirement
    ffmpeg_ver = get_ffmpeg_version()
    if not ffmpeg_ver:
        if job.format_id in ("best", "2160", "1440", "1080", "720", "audio"):
            err = make_app_error("FFMPEG_MISSING")
            job.status = "failed"
            job.error = err
            return

    job_temp_dir = settings.TEMP_DIR / job.job_id
    job_temp_dir.mkdir(parents=True, exist_ok=True)

    collected_errors = []
    current_stream_idx = 1
    total_streams = 2 if job.format_id != "audio" else 1

    try:
        cmd = build_ytdlp_command(
            temp_dir=job_temp_dir,
            canonical_url=job.url,
            format_id=job.format_id,
            ffmpeg_location=find_ffmpeg_binary(),
        )

        creation_flags = get_subprocess_creation_flags()
        env = {
            **os.environ,
            "PYTHONUTF8": "1",
            "PYTHONIOENCODING": "utf-8",
        }

        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            env=env,
            **creation_flags,
        )

        job.process = proc
        logger.info(f"Subprocess started for job {job.job_id} [PID: {proc.pid}]")

        last_format_id = None

        if proc.stdout:
            for raw_line in proc.stdout:
                line = raw_line.strip()
                if not line:
                    continue

                if line.startswith("ERROR:"):
                    collected_errors.append(line)
                    continue

                if line.startswith("PROG|"):
                    parts = line.split("|")
                    if len(parts) >= 8:
                        status_str = parts[1]
                        downloaded_str = parts[2]
                        total_str = parts[3] if parts[3] != "NA" else parts[4]
                        speed_str = parts[5]
                        eta_str = parts[6]
                        stream_format = parts[7]

                        if last_format_id and stream_format != "NA" and stream_format != last_format_id:
                            current_stream_idx = min(current_stream_idx + 1, total_streams)
                        if stream_format != "NA":
                            last_format_id = stream_format

                        stage_name = f"Downloading video ({current_stream_idx}/{total_streams})"
                        if current_stream_idx == 2 or job.format_id == "audio":
                            stage_name = f"Downloading audio ({current_stream_idx}/{total_streams})"

                        job.stage = stage_name

                        if downloaded_str != "NA":
                            try:
                                d_bytes = int(float(downloaded_str))
                                job.downloaded_bytes = d_bytes
                            except ValueError:
                                pass

                        if total_str != "NA":
                            try:
                                t_bytes = int(float(total_str))
                                job.total_bytes = t_bytes
                                if job.downloaded_bytes and t_bytes > 0:
                                    pct = (job.downloaded_bytes / t_bytes) * 100
                                    job.progress = min(max(pct, 0.0), 99.0)
                            except ValueError:
                                pass

                        if speed_str != "NA":
                            try:
                                sp = float(speed_str)
                                job.speed_bps = sp
                                k = 1024
                                if sp >= k * k:
                                    job.speed = f"{sp / (k * k):.1f} MiB/s"
                                elif sp >= k:
                                    job.speed = f"{sp / k:.1f} KiB/s"
                                else:
                                    job.speed = f"{sp:.0f} B/s"
                            except ValueError:
                                pass

                        if eta_str != "NA":
                            try:
                                job.eta = int(float(eta_str))
                            except ValueError:
                                pass

                elif line.startswith("POST|"):
                    parts = line.split("|")
                    postprocessor = parts[2] if len(parts) >= 3 else ""
                    job.status = "processing"
                    if "Merger" in postprocessor:
                        job.stage = "Merging video and audio..."
                    elif "ExtractAudio" in postprocessor:
                        job.stage = "Converting audio..."
                    else:
                        job.stage = "Finalizing..."
                    job.progress = 99.0

        proc.wait()

        if job.status == "cancelled":
            logger.info(f"Job {job.job_id} exited after cancellation.")
            return

        if proc.returncode == 0:
            candidates = []
            for ext in ("*.mp4", "*.mkv", "*.webm", "*.m4a", "*.mp3", "*.opus"):
                candidates.extend(job_temp_dir.glob(ext))

            candidates = [c for c in candidates if not c.name.endswith(".part") and not c.name.endswith(".ytdl")]

            if not candidates:
                err = make_app_error("EXTRACTION_ERROR")
                job.status = "failed"
                job.error = err
                return

            largest_file = max(candidates, key=lambda f: f.stat().st_size)
            final_ext = largest_file.suffix.lstrip(".")

            raw_title = job.title or "Video"
            safe_title = sanitize_filename(raw_title)
            final_filename = f"{safe_title} [{job.video_id}].{final_ext}"
            final_dest = settings.DOWNLOAD_DIR / final_filename

            counter = 2
            while final_dest.exists():
                final_filename = f"{safe_title} [{job.video_id}] ({counter}).{final_ext}"
                final_dest = settings.DOWNLOAD_DIR / final_filename
                counter += 1

            shutil.move(str(largest_file), str(final_dest))

            job.file_path = final_dest
            job.filename = final_filename
            job.status = "completed"
            job.stage = "Completed"
            job.progress = 100.0
            logger.info(f"Job {job.job_id} successfully saved as {final_filename}")

        else:
            err_text = "\n".join(collected_errors) if collected_errors else "Download failed"
            err = map_ytdlp_error(err_text)
            job.status = "failed"
            job.error = err
            logger.warning(f"Job {job.job_id} failed with exit code {proc.returncode}: {err.message}")

    except Exception as e:
        logger.error(f"Unexpected error running job {job.job_id}: {e}", exc_info=True)
        if job.status != "cancelled":
            job.status = "failed"
            job.error = make_app_error("SERVER_ERROR")

    finally:
        try:
            shutil.rmtree(job_temp_dir, ignore_errors=True)
        except Exception:
            pass


job_manager.register_worker(run_job)
