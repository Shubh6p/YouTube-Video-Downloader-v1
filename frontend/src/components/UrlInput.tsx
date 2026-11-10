import React from 'react';

interface UrlInputProps {
  url: string;
  onChange: (val: string) => void;
  onSubmit: () => void;
  loading: boolean;
  disabled?: boolean;
}

export const UrlInput: React.FC<UrlInputProps> = ({
  url,
  onChange,
  onSubmit,
  loading,
  disabled = false,
}) => {
  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (url.trim() && !loading && !disabled) {
      onSubmit();
    }
  };

  const handlePaste = async () => {
    try {
      const text = await navigator.clipboard.readText();
      if (text) {
        onChange(text.trim());
      }
    } catch {}
  };

  const handleClear = () => {
    onChange('');
  };

  return (
    <div className="url-input-container">
      <form className="url-input-form" onSubmit={handleSubmit}>
        <label htmlFor="youtube-url-input" className="sr-only">
          YouTube video link
        </label>
        <div className="input-glow-wrapper">
          <div className="input-icon-prefix" aria-hidden="true">
            <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"></path>
              <path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"></path>
            </svg>
          </div>
          <input
            id="youtube-url-input"
            type="text"
            placeholder="Paste YouTube link (Videos, Shorts, Music)..."
            value={url}
            onChange={(e) => onChange(e.target.value)}
            disabled={loading || disabled}
            autoComplete="off"
            autoFocus
            className="main-url-input"
          />
          <div className="input-actions-inline">
            {url ? (
              <button
                type="button"
                className="btn-inline-action"
                onClick={handleClear}
                title="Clear input"
                aria-label="Clear link input"
              >
                ✕
              </button>
            ) : (
              <button
                type="button"
                className="btn-paste-pill"
                onClick={handlePaste}
                title="Paste from clipboard"
              >
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"></path>
                  <rect x="8" y="2" width="8" height="4" rx="1" ry="1"></rect>
                </svg>
                Paste
              </button>
            )}
          </div>
          <button
            type="submit"
            className="btn-search-glow"
            disabled={!url.trim() || loading || disabled}
            aria-label="Fetch video details"
          >
            {loading ? (
              <span className="spinner-label">
                <span className="spinner" aria-hidden="true" />
                <span>Fetching...</span>
              </span>
            ) : (
              <span className="btn-label-with-icon">
                <span>Analyze</span>
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                  <line x1="5" y1="12" x2="19" y2="12"></line>
                  <polyline points="12 5 19 12 12 19"></polyline>
                </svg>
              </span>
            )}
          </button>
        </div>
      </form>
    </div>
  );
};
