import React, { useState } from 'react';
import { Diagnostics } from '../types/api';
import { formatBytes } from '../utils/format';

interface DiagnosticsDialogProps {
  diagnostics: Diagnostics | null;
  isOpen: boolean;
  onClose: () => void;
}

export const DiagnosticsDialog: React.FC<DiagnosticsDialogProps> = ({
  diagnostics,
  isOpen,
  onClose,
}) => {
  const [copied, setCopied] = useState(false);

  if (!isOpen || !diagnostics) return null;

  const handleCopy = () => {
    navigator.clipboard.writeText(diagnostics.update_command);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="modal-backdrop" onClick={onClose} role="dialog" aria-modal="true" aria-labelledby="diag-title">
      <div className="modal-card" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2 id="diag-title">About YouTube Downloader</h2>
          <button type="button" className="btn-close" onClick={onClose} aria-label="Close dialog">
            ✕
          </button>
        </div>

        <div className="modal-body">
          <div className="diag-row">
            <span className="diag-label">App Version</span>
            <span className="diag-val">{diagnostics.app_version}</span>
          </div>
          <div className="diag-row">
            <span className="diag-label">Python</span>
            <span className="diag-val">{diagnostics.python}</span>
          </div>
          <div className="diag-row">
            <span className="diag-label">yt-dlp</span>
            <span className="diag-val">{diagnostics.yt_dlp}</span>
          </div>
          <div className="diag-row">
            <span className="diag-label">FFmpeg</span>
            <span className="diag-val">
              {diagnostics.ffmpeg.available ? `v${diagnostics.ffmpeg.version}` : 'Not found ⚠️'}
            </span>
          </div>
          <div className="diag-row">
            <span className="diag-label">JS Runtime</span>
            <span className="diag-val">
              {diagnostics.js_runtime.available ? diagnostics.js_runtime.name : 'None detected'}
            </span>
          </div>
          <div className="diag-row">
            <span className="diag-label">Free Disk Space</span>
            <span className="diag-val">{formatBytes(diagnostics.free_disk_bytes)}</span>
          </div>

          <div className="update-box">
            <span className="update-label">yt-dlp Update Command:</span>
            <div className="copy-row">
              <code>{diagnostics.update_command}</code>
              <button type="button" className="btn-copy" onClick={handleCopy}>
                {copied ? 'Copied!' : 'Copy'}
              </button>
            </div>
          </div>
        </div>

        <div className="modal-footer">
          <button type="button" className="btn-primary" onClick={onClose}>
            Close
          </button>
        </div>
      </div>
    </div>
  );
};

