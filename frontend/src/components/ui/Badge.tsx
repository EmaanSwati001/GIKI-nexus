import React from 'react';

export interface BadgeProps {
  children: React.ReactNode;
  variant?: 'default' | 'sky' | 'teal' | 'navy' | 'amber' | 'emerald' | 'rose' | 'purple';
  size?: 'sm' | 'md';
  className?: string;
}

// Quiet, low-contrast labels; colour only carries status (amber = attention, rose = problem).
const VARIANTS: Record<NonNullable<BadgeProps['variant']>, string> = {
  default: 'bg-slate-100 text-slate-700',
  sky: 'bg-accent-50 text-accent-800',
  teal: 'bg-teal-50 text-teal-800',
  navy: 'bg-slate-800 text-white',
  amber: 'bg-amber-50 text-amber-800',
  emerald: 'bg-emerald-50 text-emerald-800',
  rose: 'bg-rose-50 text-rose-800',
  purple: 'bg-violet-50 text-violet-800',
};

export const Badge: React.FC<BadgeProps> = ({ children, variant = 'default', size = 'md', className = '' }) => (
  <span
    className={`inline-flex items-center gap-1 rounded font-medium ${VARIANTS[variant]} ${
      size === 'sm' ? 'px-1.5 py-0.5 text-[11px]' : 'px-2 py-0.5 text-xs'
    } ${className}`}
  >
    {children}
  </span>
);

export default Badge;
