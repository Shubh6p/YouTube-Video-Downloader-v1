// API response and domain interfaces mirroring backend schemas

export interface ErrorDetail {
  code: string;
  message: string;
  hint?: string | null;
  request_id?: string | null;
}

export interface ApiErrorBody {
  error: ErrorDetail;
}

export interface VideoFormat {
  format_id: string;
  quality: string;
  ext: string;
  has_video: boolean;
  has_audio: boolean;
  approx_size_bytes?: number | null;
}

export interface VideoInfo {
  id: string;
  title: string;
  thumbnail: string;
  duration: number;
  uploader: string;
  formats: VideoFormat[];
}

export interface DependencyStatus {
  available: boolean;
  version?: string | null;
  name?: string | null;
}

export interface Diagnostics {
  app_version: string;
  python: string;
  yt_dlp: string;
  ffmpeg: DependencyStatus;
  js_runtime: DependencyStatus;
  download_dir_writable: boolean;
  free_disk_bytes: number;
  update_command: string;
}

export type JobStatus =
  | 'queued'
  | 'downloading'
  | 'processing'
  | 'completed'
  | 'failed'
  | 'cancelled';

export interface DownloadJob {
  job_id: string;
  status: JobStatus;
  stage: string;
  progress: number;
  downloaded_bytes?: number | null;
  total_bytes?: number | null;
  speed_bps?: number | null;
  speed?: string | null;
  eta?: number | null;
  filename?: string | null;
  error?: ErrorDetail | null;
}

