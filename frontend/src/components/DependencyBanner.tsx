import React from 'react';
import { Diagnostics } from '../types/api';

interface DependencyBannerProps {
  diagnostics: Diagnostics | null;
}

export const DependencyBanner: React.FC<DependencyBannerProps> = ({ diagnostics }) => {
  if (!diagnostics) return null;

  const isFfmpegMissing = !diagnostics.ffmpeg.available;

  if (!isFfmpegMissing) {
    return null;
  }

  return (
    <div className="warning-banner" role="alert">
      <div className="warning-icon" aria-hidden="true">⚠️</div>
      <div className="warning-text">
        <strong>FFmpeg was not found.</strong>
        <span>
          {' '}Please install FFmpeg and make sure it is on your PATH to enable full HD downloads and audio conversion.
        </span>
      </div>
    </div>
  );
};

