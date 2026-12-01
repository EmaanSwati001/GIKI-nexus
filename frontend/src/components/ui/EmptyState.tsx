import React from 'react';
import type { LucideIcon } from 'lucide-react';

interface EmptyStateProps {
  icon?: LucideIcon;
  title: string;
  description?: string;
  action?: { label: string; onClick: () => void };
  className?: string;
}

export const EmptyState: React.FC<EmptyStateProps> = ({ icon: Icon, title, description, action, className = '' }) => (
  <div className={`text-center py-14 px-6 border border-dashed border-slate-300 rounded-lg ${className}`}>
    {Icon && <Icon className="w-6 h-6 mx-auto text-slate-400 mb-3" />}
    <p className="font-medium text-slate-800">{title}</p>
    {description && <p className="mt-1 text-sm text-slate-500 max-w-md mx-auto">{description}</p>}
    {action && (
      <button onClick={action.onClick} className="btn-secondary mt-4">
        {action.label}
      </button>
    )}
  </div>
);

export default EmptyState;
