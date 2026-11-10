import React from 'react';
import { DownloadJob } from '../types/api';
import { formatBytes, formatEta } from '../utils/format';
import { downloadFileUrl } from '../services/api';

interface DownloadProgressProps {
  job: DownloadJob;
  onCancel: () => void;
  onReset: () => void;
}

export const DownloadProgress: React.FC<DownloadProgressProps> = ({
  job,
  onCancel,
  onReset,
}) => {
  const isCompleted = job.status === 'completed';
  const isCancelled = job.status === 'cancelled';
  const isActive = job.status === 'downloading' || job.status === 'processing' || job.status === 'queued';

  const progressPercent = Math.min(Math.max(job.progress || 0, 0), 100);

  return (
    <div className="download-progress-card glass-panel" aria-live="polite">
      {isActive && (
        <div className="active-progress-section">
          <div className="progress-top-status">
            <div className="stage-indicator">
              <span className="pulse-beacon" />
              <div className="stage-text-group">
                <span className="stage-title">{job.stage || 'Processing...'}</span>
                <span className="stage-subtext">
                  {job.status === 'processing'
                    ? 'Merging streams using FFmpeg encoder...'
                    : 'Fetching streams directly with yt-dlp'}
                </span>
              </div>
            </div>
            <div className="progress-big-number">
              <span className="num">{Math.floor(progressPercent)}</span>
              <span className="pct">%</span>
            </div>
          </div>

          <div
            className="progress-bar-track modern"
            role="progressbar"
            aria-valuenow={Math.floor(progressPercent)}
            aria-valuemin={0}
            aria-valuemax={100}
            aria-label="Download progress"
          >
            <div
              className="progress-bar-fill animated-shimmer"
              style={{ width: `${progressPercent}%` }}
            />
          </div>

          <div className="metrics-dashboard">
            <div className="metric-box">
              <span className="metric-label">Speed</span>
              <span className="metric-val">{job.speed || '—'}</span>
            </div>
            <div className="metric-box">
              <span className="metric-label">Transferred</span>
              <span className="metric-val">
                {formatBytes(job.downloaded_bytes)}
                <span className="metric-sub">
                  {job.total_bytes ? ` / ${formatBytes(job.total_bytes)}` : ''}
                </span>
              </span>
            </div>
            <div className="metric-box">
              <span className="metric-label">Time Left</span>
              <span className="metric-val">{job.eta != null ? formatEta(job.eta) : '—'}</span>
            </div>
          </div>

          <div className="progress-actions">
            <button type="button" className="btn-cancel-glass" onClick={onCancel}>
              <span className="cancel-icon">✕</span> Cancel Download
            </button>
          </div>
        </div>
      )}

      {isCompleted && (
        <div className="completed-card celebration-flow">
          <div className="celebration-badge" aria-hidden="true">
            <svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
              <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"></path>
              <polyline points="22 4 12 14.01 9 11.01"></polyline>
            </svg>
          </div>
          <h3 className="completed-heading">Download Complete!</h3>
          <p className="completed-tagline">Your media file was merged, encoded, and is ready to save.</p>
          
          <div className="file-info-preview-box">
            <div className="file-media-type-icon">📁</div>
            <div className="file-preview-details">
              <span className="filename-preview">{job.filename}</span>
              <span className="file-ready-badge">Ready for export</span>
            </div>
          </div>

          <div className="completed-actions">
            <a
              href={downloadFileUrl(job.job_id)}
              download={job.filename || true}
              className="btn-save-glow"
            >
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
                <polyline points="7 10 12 15 17 10"></polyline>
                <line x1="12" y1="15" x2="12" y2="3"></line>
              </svg>
              <span>Save File to Device</span>
            </a>
            <button type="button" className="btn-secondary-modern" onClick={onReset}>
              Convert Another Video
            </button>
          </div>
        </div>
      )}

      {isCancelled && (
        <div className="cancelled-banner celebration-flow">
          <div className="cancel-badge-icon">🛑</div>
          <h3>Download Cancelled</h3>
          <p>The download was stopped and all temporary segments have been deleted.</p>
          <button type="button" className="btn-primary" onClick={onReset}>
            Start Over
          </button>
        </div>
      )}
    </div>
  );
};
