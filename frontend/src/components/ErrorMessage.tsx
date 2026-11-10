import React from 'react';
import { ErrorDetail } from '../types/api';

interface ErrorMessageProps {
  error: ErrorDetail;
  onRetry?: () => void;
}

export const ErrorMessage: React.FC<ErrorMessageProps> = ({ error, onRetry }) => {
  return (
    <div className="error-banner" role="alert" aria-live="assertive">
      <div className="error-icon" aria-hidden="true">⚠️</div>
      <div className="error-content">
        <p className="error-title">{error.message}</p>
        {error.hint && <p className="error-hint">{error.hint}</p>}
        {onRetry && (
          <button type="button" className="btn-retry" onClick={onRetry}>
            Try again
          </button>
        )}
      </div>
    </div>
  );
};

