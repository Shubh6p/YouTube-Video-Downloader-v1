import React from 'react';
import { VideoInfo as VideoInfoType } from '../types/api';
import { formatDuration } from '../utils/format';

interface VideoInfoProps {
  info: VideoInfoType;
}

export const VideoInfo: React.FC<VideoInfoProps> = ({ info }) => {
  return (
    <div className="video-card glass-panel">
      <div className="thumbnail-container">
        {info.thumbnail ? (
          <img
            src={info.thumbnail}
            alt={info.title}
            className="video-thumbnail"
            loading="lazy"
          />
        ) : (
          <div className="thumbnail-placeholder" />
        )}
        <div className="thumbnail-overlay">
          <div className="play-pulse-icon">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="currentColor">
              <polygon points="5 3 19 12 5 21 5 3"></polygon>
            </svg>
          </div>
        </div>
        {info.duration > 0 && (
          <span className="duration-badge">{formatDuration(info.duration)}</span>
        )}
      </div>

      <div className="video-details">
        <div className="channel-tag">
          <span className="channel-icon">📺</span>
          <span className="channel-name">{info.uploader}</span>
        </div>
        <h2 className="video-title" title={info.title}>
          {info.title}
        </h2>
        <div className="video-meta-chips">
          <span className="meta-chip">
            <span className="chip-dot" /> Ready to save
          </span>
          <span className="meta-chip meta-chip-subtle">
            ID: {info.id}
          </span>
        </div>
      </div>
    </div>
  );
};
