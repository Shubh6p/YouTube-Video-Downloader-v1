import React, { useState } from 'react';
import { Diagnostics } from '../types/api';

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
  const [copiedDiscord, setCopiedDiscord] = useState(false);

  if (!isOpen) return null;

  const handleCopy = () => {
    if (diagnostics?.update_command) {
      navigator.clipboard.writeText(diagnostics.update_command);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  const handleCopyDiscord = () => {
    navigator.clipboard.writeText('AB#0001');
    setCopiedDiscord(true);
    setTimeout(() => setCopiedDiscord(false), 2000);
  };

  return (
    <div className="modal-backdrop" onClick={onClose} role="dialog" aria-modal="true" aria-labelledby="about-title">
      <div className="modal-card" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div className="modal-title-group">
            <span className="creator-avatar">AB</span>
            <div>
              <h2 id="about-title">Creator Profile</h2>
              <p className="modal-subtitle">MediaVault YouTube Downloader</p>
            </div>
          </div>
          <button type="button" className="btn-close" onClick={onClose} aria-label="Close dialog">
            ✕
          </button>
        </div>

        <div className="modal-body creator-profile-body">
          {/* Creator Profile Information */}
          <div className="profile-card">
            <div className="profile-row">
              <span className="profile-label">👤 Owner</span>
              <span className="profile-val highlight">AB</span>
            </div>
            <div className="profile-row">
              <span className="profile-label">⚡ GitHub</span>
              <a
                href="https://github.com/shubh6p"
                target="_blank"
                rel="noreferrer noopener"
                className="profile-link"
              >
                @shubh6p ↗
              </a>
            </div>
            <div className="profile-row">
              <span className="profile-label">📸 Instagram</span>
              <a
                href="https://instagram.com/ab_html"
                target="_blank"
                rel="noreferrer noopener"
                className="profile-link instagram-accent"
              >
                @ab_html ↗
              </a>
            </div>
            <div className="profile-row">
              <span className="profile-label">🐦 Twitter / X</span>
              <a
                href="https://x.com/ab_html"
                target="_blank"
                rel="noreferrer noopener"
                className="profile-link twitter-accent"
              >
                @ab_html ↗
              </a>
            </div>
            <div className="profile-row">
              <span className="profile-label">💼 LinkedIn</span>
              <a
                href="https://linkedin.com/in/shubh6p"
                target="_blank"
                rel="noreferrer noopener"
                className="profile-link linkedin-accent"
              >
                Connect ↗
              </a>
            </div>
            <div className="profile-row">
              <span className="profile-label">🎮 Discord</span>
              <button
                type="button"
                className="profile-link discord-accent btn-clickable-link"
                onClick={handleCopyDiscord}
                title="Click to copy Discord handle"
              >
                {copiedDiscord ? 'Copied handle!' : 'Copy Discord'}
              </button>
            </div>
          </div>

          {/* Quick Engine Status */}
          {diagnostics && (
            <div className="compact-specs-box">
              <span className="specs-title">Engine Quick Status</span>
              <div className="specs-grid">
                <div className="spec-item">
                  <span className="spec-k">FFmpeg</span>
                  <span className="spec-v">{diagnostics.ffmpeg.available ? 'Ready ✅' : 'Missing ⚠️'}</span>
                </div>
                <div className="spec-item">
                  <span className="spec-k">yt-dlp</span>
                  <span className="spec-v">{diagnostics.yt_dlp}</span>
                </div>
              </div>
              <div className="copy-row-compact">
                <code>{diagnostics.update_command}</code>
                <button type="button" className="btn-copy-sm" onClick={handleCopy}>
                  {copied ? 'Copied' : 'Copy'}
                </button>
              </div>
            </div>
          )}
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
