import React, { useState } from 'react';
import { VideoFormat } from '../types/api';
import { formatBytes } from '../utils/format';

interface FormatSelectorProps {
  formats: VideoFormat[];
  selectedFormatId: string;
  onSelect: (formatId: string) => void;
  disabled?: boolean;
}

export const FormatSelector: React.FC<FormatSelectorProps> = ({
  formats,
  selectedFormatId,
  onSelect,
  disabled = false,
}) => {
  const [tab, setTab] = useState<'video' | 'audio'>('video');

  const videoFormats = formats.filter((f) => f.has_video);
  const audioFormats = formats.filter((f) => !f.has_video);

  const displayFormats = tab === 'video' ? videoFormats : (audioFormats.length > 0 ? audioFormats : formats);

  return (
    <fieldset className="format-selector glass-panel" disabled={disabled}>
      <div className="format-header">
        <legend className="format-legend">Choose Quality</legend>

        {audioFormats.length > 0 && (
          <div className="format-pill-tabs" role="tablist">
            <button
              type="button"
              role="tab"
              aria-selected={tab === 'video'}
              className={`pill-tab ${tab === 'video' ? 'active' : ''}`}
              onClick={() => {
                setTab('video');
                if (videoFormats.length > 0 && selectedFormatId === 'audio') {
                  onSelect(videoFormats[0].format_id);
                }
              }}
            >
              🎬 Video & Sound
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={tab === 'audio'}
              className={`pill-tab ${tab === 'audio' ? 'active' : ''}`}
              onClick={() => {
                setTab('audio');
                if (audioFormats.length > 0) {
                  onSelect(audioFormats[0].format_id);
                }
              }}
            >
              🎵 Audio Only
            </button>
          </div>
        )}
      </div>

      <div className="format-options-grid">
        {displayFormats.map((f) => {
          const isSelected = f.format_id === selectedFormatId;
          const isBest = f.format_id === 'best';
          const isHighRes = ['2160', '1440', '1080'].includes(f.format_id);

          return (
            <label
              key={f.format_id}
              className={`format-option-card ${isSelected ? 'selected' : ''} ${isBest ? 'is-best' : ''}`}
            >
              <input
                type="radio"
                name="video-format"
                value={f.format_id}
                checked={isSelected}
                onChange={() => onSelect(f.format_id)}
                className="sr-only"
              />
              <div className="format-card-top">
                <span className="format-badge-ext">{f.ext.toUpperCase()}</span>
                {isBest && <span className="format-badge-highlight">TOP</span>}
                {isHighRes && !isBest && <span className="format-badge-hd">HD</span>}
              </div>
              <span className="format-quality">{f.quality}</span>
              
              {/* Estimated File Size Tag */}
              <div className="format-size-tag">
                <span className="size-icon">📦</span>
                <span className="size-val">
                  {f.approx_size_bytes ? `~${formatBytes(f.approx_size_bytes)}` : 'Est. pending'}
                </span>
              </div>

              <span className="format-subtext">
                {f.has_video && f.has_audio
                  ? 'Video + Audio merged'
                  : !f.has_video
                  ? 'High bitrate MP3'
                  : 'Direct Stream'}
              </span>
              <div className="format-selection-indicator">
                <div className="check-circle">✓</div>
              </div>
            </label>
          );
        })}
      </div>
    </fieldset>
  );
};
