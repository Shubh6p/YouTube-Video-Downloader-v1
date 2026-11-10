import { VideoInfo, DownloadJob, ErrorDetail } from '../types/api';

export type AppStatus =
  | 'IDLE'
  | 'VALIDATING_URL'
  | 'FETCHING_INFO'
  | 'SHOWING_FORMATS'
  | 'READY'
  | 'DOWNLOADING'
  | 'PROCESSING'
  | 'COMPLETED'
  | 'CANCELLED'
  | 'INVALID_URL'
  | 'VIDEO_UNAVAILABLE'
  | 'NO_FORMAT_AVAILABLE'
  | 'EXTRACTION_ERROR'
  | 'DOWNLOAD_ERROR'
  | 'SERVER_ERROR';

export interface AppState {
  status: AppStatus;
  url: string;
  videoInfo: VideoInfo | null;
  selectedFormatId: string;
  job: DownloadJob | null;
  error: ErrorDetail | null;
}

export const initialState: AppState = {
  status: 'IDLE',
  url: '',
  videoInfo: null,
  selectedFormatId: 'best',
  job: null,
  error: null,
};

export type AppAction =
  | { type: 'SET_URL'; payload: string }
  | { type: 'SUBMIT_URL' }
  | { type: 'FETCH_INFO_SUCCESS'; payload: VideoInfo }
  | { type: 'FETCH_INFO_ERROR'; payload: ErrorDetail }
  | { type: 'SELECT_FORMAT'; payload: string }
  | { type: 'START_DOWNLOAD'; payload: { jobId: string } }
  | { type: 'UPDATE_JOB'; payload: DownloadJob }
  | { type: 'DOWNLOAD_FAILED'; payload: ErrorDetail }
  | { type: 'CANCELLED' }
  | { type: 'RESET' };

function mapErrorCodeToStatus(code: string): AppStatus {
  switch (code) {
    case 'INVALID_URL':
    case 'PLAYLIST_NOT_SUPPORTED':
      return 'INVALID_URL';
    case 'VIDEO_UNAVAILABLE':
    case 'PRIVATE_OR_RESTRICTED':
    case 'LIVE_NOT_SUPPORTED':
    case 'BOT_CHECK':
      return 'VIDEO_UNAVAILABLE';
    case 'NO_FORMAT_AVAILABLE':
      return 'NO_FORMAT_AVAILABLE';
    case 'EXTRACTION_ERROR':
    case 'RATE_LIMITED':
      return 'EXTRACTION_ERROR';
    case 'NETWORK_ERROR':
    case 'FFMPEG_MISSING':
    case 'DISK_FULL':
      return 'DOWNLOAD_ERROR';
    default:
      return 'SERVER_ERROR';
  }
}

export function appReducer(state: AppState, action: AppAction): AppState {
  switch (action.type) {
    case 'SET_URL':
      return {
        ...state,
        url: action.payload,
        error: null,
      };

    case 'SUBMIT_URL':
      return {
        ...state,
        status: 'FETCHING_INFO',
        videoInfo: null,
        job: null,
        error: null,
      };

    case 'FETCH_INFO_SUCCESS': {
      const defaultFormat = action.payload.formats.length > 0
        ? action.payload.formats[0].format_id
        : 'best';
      return {
        ...state,
        status: 'READY',
        videoInfo: action.payload,
        selectedFormatId: defaultFormat,
        error: null,
      };
    }

    case 'FETCH_INFO_ERROR':
      return {
        ...state,
        status: mapErrorCodeToStatus(action.payload.code),
        error: action.payload,
        videoInfo: null,
      };

    case 'SELECT_FORMAT':
      return {
        ...state,
        selectedFormatId: action.payload,
      };

    case 'START_DOWNLOAD':
      return {
        ...state,
        status: 'DOWNLOADING',
        error: null,
      };

    case 'UPDATE_JOB': {
      const nextJob = action.payload;
      let nextStatus = state.status;
      if (nextJob.status === 'completed') {
        nextStatus = 'COMPLETED';
      } else if (nextJob.status === 'processing') {
        nextStatus = 'PROCESSING';
      } else if (nextJob.status === 'cancelled') {
        nextStatus = 'CANCELLED';
      } else if (nextJob.status === 'failed') {
        nextStatus = 'DOWNLOAD_ERROR';
      } else if (nextJob.status === 'downloading') {
        nextStatus = 'DOWNLOADING';
      }

      return {
        ...state,
        status: nextStatus,
        job: nextJob,
        error: nextJob.error || state.error,
      };
    }

    case 'DOWNLOAD_FAILED':
      return {
        ...state,
        status: mapErrorCodeToStatus(action.payload.code),
        error: action.payload,
      };

    case 'CANCELLED':
      return {
        ...state,
        status: 'CANCELLED',
      };

    case 'RESET':
      return {
        ...initialState,
      };

    default:
      return state;
  }
}

