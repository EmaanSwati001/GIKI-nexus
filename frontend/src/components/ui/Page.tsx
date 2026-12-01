import React from 'react';
import { Link } from 'react-router-dom';
import { ChevronLeft } from 'lucide-react';

/** Page title block: optional back link, eyebrow, title, one-line description, actions. */
export const PageHeader: React.FC<{
  title: React.ReactNode;
  eyebrow?: React.ReactNode;
  description?: React.ReactNode;
  actions?: React.ReactNode;
  back?: { to: string; label: string };
  children?: React.ReactNode;
}> = ({ title, eyebrow, description, actions, back, children }) => (
  <header className="mb-8">
    {back && (
      <Link to={back.to} className="inline-flex items-center gap-1 text-sm text-slate-500 hover:text-slate-800 mb-4">
        <ChevronLeft className="w-4 h-4" />
        {back.label}
      </Link>
    )}
    <div className="flex flex-col sm:flex-row sm:items-end gap-4 justify-between">
      <div className="min-w-0">
        {eyebrow && <div className="eyebrow mb-2">{eyebrow}</div>}
        <h1 className="page-title">{title}</h1>
        {description && <p className="mt-2 text-slate-600 max-w-2xl">{description}</p>}
      </div>
      {actions && <div className="flex flex-wrap gap-2 shrink-0">{actions}</div>}
    </div>
    {children}
  </header>
);

/** A titled section separated from the previous one by whitespace, not a box. */
export const Section: React.FC<{
  title?: React.ReactNode;
  action?: React.ReactNode;
  children: React.ReactNode;
  className?: string;
  id?: string;
}> = ({ title, action, children, className = '', id }) => (
  <section id={id} className={`mt-10 first:mt-0 ${className}`}>
    {(title || action) && (
      <div className="flex items-baseline justify-between gap-4 mb-3">
        {title && <h2 className="section-title">{title}</h2>}
        {action && <div className="text-sm">{action}</div>}
      </div>
    )}
    {children}
  </section>
);

/** Inline key facts, e.g. "Credits 3-0-3 · Department FCSE · Level Undergraduate". */
export const Facts: React.FC<{ items: { label: string; value: React.ReactNode }[]; className?: string }> = ({
  items,
  className = '',
}) => {
  const shown = items.filter((i) => i.value !== null && i.value !== undefined && i.value !== '');
  if (!shown.length) return null;
  return (
    <dl className={`flex flex-wrap gap-x-8 gap-y-3 ${className}`}>
      {shown.map((i) => (
        <div key={i.label}>
          <dt className="eyebrow">{i.label}</dt>
          <dd className="mt-0.5 text-sm text-slate-900">{i.value}</dd>
        </div>
      ))}
    </dl>
  );
};

/** Row of filters above a list. */
export const FilterBar: React.FC<{ children: React.ReactNode; summary?: React.ReactNode }> = ({ children, summary }) => (
  <div className="mb-4">
    <div className="flex flex-col sm:flex-row gap-2">{children}</div>
    {summary && <p className="mt-3 text-sm text-slate-500">{summary}</p>}
  </div>
);

/** "Showing 50 of 994 · Show more" footer for long lists. */
export const ShowMore: React.FC<{ shown: number; total: number; onMore: () => void; loading?: boolean }> = ({
  shown,
  total,
  onMore,
  loading,
}) =>
  shown < total ? (
    <div className="flex items-center justify-between mt-4 text-sm text-slate-500">
      <span>
        Showing {shown.toLocaleString()} of {total.toLocaleString()}
      </span>
      <button onClick={onMore} disabled={loading} className="btn-secondary">
        {loading ? 'Loading…' : 'Show more'}
      </button>
    </div>
  ) : null;

/** Plain select styled like the inputs. */
export const Select: React.FC<React.SelectHTMLAttributes<HTMLSelectElement>> = ({ className = '', children, ...rest }) => (
  <select {...rest} className={`input-field sm:w-auto sm:max-w-[15rem] pr-8 truncate ${className}`}>
    {children}
  </select>
);
