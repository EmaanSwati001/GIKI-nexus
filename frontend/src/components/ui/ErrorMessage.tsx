import React from 'react';

interface ErrorMessageProps {
  message: string;
  onRetry?: () => void;
  className?: string;
}

export const ErrorMessage: React.FC<ErrorMessageProps> = ({ message, onRetry, className = '' }) => (
  <div className={`flex items-start justify-between gap-4 p-4 rounded-lg border border-rose-200 bg-rose-50 text-sm text-rose-800 ${className}`} role="alert">
    <span>{message}</span>
    {onRetry && (
      <button onClick={onRetry} className="font-medium underline underline-offset-2 shrink-0">
        Try again
      </button>
    )}
  </div>
);

export default ErrorMessage;
