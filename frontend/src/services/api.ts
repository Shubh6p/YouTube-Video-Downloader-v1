import { VideoInfo, Diagnostics, DownloadJob } from '../types/api';

export class ApiError extends Error {
  code: string;
  hint?: string | null;
  requestId?: string | null;

  constructor(code: string, message: string, hint?: string | null, requestId?: string | null) {
    super(message);
    this.name = 'ApiError';
    this.code = code;
    this.hint = hint;
    this.requestId = requestId;
  }
}

async function request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers || {});
  if (!headers.has('Content-Type') && options.body && typeof options.body === 'string') {
    headers.set('Content-Type', 'application/json');
  }

  let response: Response;
  try {
    response = await fetch(endpoint, {
      ...options,
      headers,
    });
  } catch (_err) {
    throw new ApiError(
      'SERVER_ERROR',
      'Cannot reach the local server.',
      'Is python run.py still running?'
    );
  }

  let data: any = null;
  const contentType = response.headers.get('content-type') || '';
  if (contentType.includes('application/json')) {
    try {
      data = await response.json();
    } catch {
      // Non-parseable JSON fallback
    }
  } else {
    try {
      const text = await response.text();
      data = { message: text };
    } catch {}
  }

  if (!response.ok) {
    if (data && data.error && typeof data.error === 'object') {
      const err = data.error;
      throw new ApiError(err.code || 'SERVER_ERROR', err.message || 'An error occurred.', err.hint, err.request_id);
    }
    throw new ApiError(
      'SERVER_ERROR',
      data?.message || `Server responded with HTTP ${response.status}`,
      'Check server terminal logs for details.'
    );
  }

  return data as T;
}

export async function getDiagnostics(): Promise<Diagnostics> {
  return request<Diagnostics>('/api/diagnostics');
}

export async function getVideoInfo(url: string): Promise<VideoInfo> {
  return request<VideoInfo>('/api/video/info', {
    method: 'POST',
    body: JSON.stringify({ url }),
  });
}

export async function startDownload(url: string, formatId: string, title?: string): Promise<{ job_id: string; status: string }> {
  return request<{ job_id: string; status: string }>('/api/download', {
    method: 'POST',
    body: JSON.stringify({ url, format_id: formatId, title }),
  });
}

export async function getDownloadStatus(jobId: string): Promise<DownloadJob> {
  return request<DownloadJob>(`/api/download/${jobId}`);
}

export async function cancelDownload(jobId: string): Promise<DownloadJob> {
  return request<DownloadJob>(`/api/download/${jobId}/cancel`, {
    method: 'POST',
  });
}

export function downloadFileUrl(jobId: string): string {
  return `/api/download/${jobId}/file`;
}
