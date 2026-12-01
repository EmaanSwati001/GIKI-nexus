import React from 'react';

interface LoadingSpinnerProps {
  size?: 'sm' | 'md' | 'lg';
  message?: string;
  className?: string;
}

export const LoadingSpinner: React.FC<LoadingSpinnerProps> = ({ size = 'md', message, className = '' }) => {
  const dims = { sm: 'w-4 h-4', md: 'w-6 h-6', lg: 'w-8 h-8' }[size];
  return (
    <div className={`flex items-center justify-center gap-3 py-12 text-sm text-slate-500 ${className}`} role="status">
      <span className={`${dims} border-2 border-slate-300 border-t-accent-700 rounded-full animate-spin`} />
      <span>{message || 'Loading…'}</span>
    </div>
  );
};

export default LoadingSpinner;
