import { useReducer, useEffect, useState, useCallback } from 'react';
import { appReducer, initialState } from './state/appReducer';
import { getVideoInfo, startDownload, cancelDownload, getDiagnostics } from './services/api';
import { Diagnostics, DownloadJob } from './types/api';
import { useDownloadProgress } from './hooks/useDownloadProgress';
import { UrlInput } from './components/UrlInput';
import { VideoInfo } from './components/VideoInfo';
import { FormatSelector } from './components/FormatSelector';
import { DownloadProgress } from './components/DownloadProgress';
import { ErrorMessage } from './components/ErrorMessage';
import { DependencyBanner } from './components/DependencyBanner';
import { ThemeToggle } from './components/ThemeToggle';
import { DiagnosticsDialog } from './components/DiagnosticsDialog';

export function App() {
  const [state, dispatch] = useReducer(appReducer, initialState);
  const [diagnostics, setDiagnostics] = useState<Diagnostics | null>(null);
  const [isAboutOpen, setIsAboutOpen] = useState(false);

  useEffect(() => {
    getDiagnostics()
      .then(setDiagnostics)
      .catch((err) => console.error('Failed to load diagnostics', err));
  }, []);

  const handleJobUpdate = useCallback((job: DownloadJob) => {
    dispatch({ type: 'UPDATE_JOB', payload: job });
  }, []);

  useDownloadProgress({
    jobId: state.job ? state.job.job_id : null,
    onUpdate: handleJobUpdate,
  });

  // Cancel download automatically when window/tab is closed or unloaded
  useEffect(() => {
    const handleBeforeUnload = () => {
      if (state.job && ['downloading', 'processing', 'queued'].includes(state.job.status)) {
        // Send cancel beacon if supported
        navigator.sendBeacon(`/api/download/${state.job.job_id}/cancel`);
      }
    };

    window.addEventListener('beforeunload', handleBeforeUnload);
    return () => window.removeEventListener('beforeunload', handleBeforeUnload);
  }, [state.job]);

  const handleUrlChange = (url: string) => {
    dispatch({ type: 'SET_URL', payload: url });
  };

  const handleGetVideo = async () => {
    if (!state.url.trim()) return;
    dispatch({ type: 'SUBMIT_URL' });

    try {
      const info = await getVideoInfo(state.url);
      dispatch({ type: 'FETCH_INFO_SUCCESS', payload: info });
    } catch (err: any) {
      dispatch({
        type: 'FETCH_INFO_ERROR',
        payload: {
          code: err.code || 'SERVER_ERROR',
          message: err.message || 'An unexpected error occurred.',
          hint: err.hint,
        },
      });
    }
  };

  const handleSelectFormat = (formatId: string) => {
    dispatch({ type: 'SELECT_FORMAT', payload: formatId });
  };

  const handleStartDownload = async () => {
    if (!state.url || !state.selectedFormatId) return;
    try {
      const videoTitle = state.videoInfo?.title;
      const res = await startDownload(state.url, state.selectedFormatId, videoTitle);
      dispatch({
        type: 'START_DOWNLOAD',
        payload: { jobId: res.job_id },
      });
      dispatch({
        type: 'UPDATE_JOB',
        payload: {
          job_id: res.job_id,
          status: 'queued',
          stage: 'Queued...',
          progress: 0.0,
        },
      });
    } catch (err: any) {
      dispatch({
        type: 'DOWNLOAD_FAILED',
        payload: {
          code: err.code || 'SERVER_ERROR',
          message: err.message || 'Failed to start download.',
          hint: err.hint,
        },
      });
    }
  };

  const handleCancelDownload = async () => {
    if (!state.job) return;
    try {
      await cancelDownload(state.job.job_id);
      dispatch({ type: 'CANCELLED' });
    } catch (err) {
      console.error('Cancel request failed', err);
    }
  };

  const handleReset = () => {
    dispatch({ type: 'RESET' });
  };

  const isFetching = state.status === 'FETCHING_INFO';
  const isJobActive =
    state.status === 'DOWNLOADING' ||
    state.status === 'PROCESSING' ||
    state.status === 'COMPLETED' ||
    state.status === 'CANCELLED';

  const hasError = state.error !== null;

  return (
    <div className="app-shell">
      {/* Background ambient lighting orbs */}
      <div className="ambient-orb ambient-orb-1" aria-hidden="true" />
      <div className="ambient-orb ambient-orb-2" aria-hidden="true" />

      <div className="app">
        <header className="app-header">
          <div className="header-top">
            <div className="logo-badge">
              <div className="yt-play-icon">
                <svg viewBox="0 0 24 24" fill="currentColor">
                  <path d="M19.615 3.184c-3.604-.246-11.631-.245-15.23 0-3.897.266-4.356 2.62-4.385 8.816.029 6.185.484 8.549 4.385 8.816 3.6.245 11.626.246 15.23 0 3.897-.266 4.356-2.62 4.385-8.816-.029-6.185-.484-8.549-4.385-8.816zm-10.615 12.816v-8l8 3.993-8 4.007z"/>
                </svg>
              </div>
              <span className="brand-text">MediaVault</span>
            </div>

            <div className="header-actions">
              <button
                type="button"
                className="btn-glass-icon"
                onClick={() => setIsAboutOpen(true)}
                title="Creator & Links"
                aria-label="Open Creator Info"
              >
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <circle cx="12" cy="12" r="10"></circle>
                  <line x1="12" y1="16" x2="12" y2="12"></line>
                  <line x1="12" y1="8" x2="12.01" y2="8"></line>
                </svg>
              </button>
              <ThemeToggle />
            </div>
          </div>

          <div className="header-hero-text">
            <h1 className="hero-title">
              Download YouTube Media <span className="gradient-text">In Seconds</span>
            </h1>
            <p className="subtitle">
              High-speed, 100% local video & audio downloader powered by yt-dlp & FFmpeg.
            </p>
          </div>
        </header>

        <DependencyBanner diagnostics={diagnostics} />

        <main className="main-content">
          {!isJobActive && (
            <UrlInput
              url={state.url}
              onChange={handleUrlChange}
              onSubmit={handleGetVideo}
              loading={isFetching}
            />
          )}

          {hasError && state.error && !isJobActive && (
            <ErrorMessage
              error={state.error}
              onRetry={state.url ? handleGetVideo : undefined}
            />
          )}

          {state.videoInfo && !isJobActive && (
            <div className="video-section-flow">
              <VideoInfo info={state.videoInfo} />
              <FormatSelector
                formats={state.videoInfo.formats}
                selectedFormatId={state.selectedFormatId}
                onSelect={handleSelectFormat}
                disabled={isFetching}
              />
              <div className="action-row">
                <button
                  type="button"
                  className="btn-download-glow"
                  onClick={handleStartDownload}
                >
                  <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                    <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
                    <polyline points="7 10 12 15 17 10"></polyline>
                    <line x1="12" y1="15" x2="12" y2="3"></line>
                  </svg>
                  <span>Start Instant Download</span>
                </button>
              </div>
            </div>
          )}

          {isJobActive && state.job && (
            <DownloadProgress
              job={state.job}
              onCancel={handleCancelDownload}
              onReset={handleReset}
            />
          )}
        </main>

        <footer className="app-footer">
          <div className="footer-content">
            <p className="intended-use-text">
              A local video downloader interface powered by yt-dlp, for content you are
              authorised to download or where downloading is otherwise permitted.
            </p>
            <div className="footer-links">
              <span className="badge-local-secure">🔒 Local Sandbox Only</span>
              <button
                type="button"
                className="link-about"
                onClick={() => setIsAboutOpen(true)}
              >
                Creator & Socials
              </button>
            </div>
          </div>
        </footer>

        <DiagnosticsDialog
          diagnostics={diagnostics}
          isOpen={isAboutOpen}
          onClose={() => setIsAboutOpen(false)}
        />
      </div>
    </div>
  );
}

export default App;
