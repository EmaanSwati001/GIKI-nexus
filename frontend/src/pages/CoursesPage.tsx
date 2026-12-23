import React, { useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { getCourses } from '../services/api';
import { useUnits } from '../hooks/useUnits';
import { usePaged, useDebounced } from '../hooks/usePaged';
import { PageHeader, FilterBar, ShowMore, Select } from '../components/ui/Page';
import SearchInput from '../components/ui/SearchInput';
import LoadingSpinner from '../components/ui/LoadingSpinner';
import ErrorMessage from '../components/ui/ErrorMessage';
import EmptyState from '../components/ui/EmptyState';
import type { Course } from '../types';

export const CoursesPage: React.FC = () => {
  const [params, setParams] = useSearchParams();
  const { units, short } = useUnits();
  const [search, setSearch] = useState(params.get('search') || '');
  const unit = params.get('unit') || '';
  const level = (params.get('level') || '') as '' | 'undergraduate' | 'graduate';
  const type = params.get('type') || '';
  const q = useDebounced(search.trim());

  const setParam = (key: string, value: string) => {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value);
    else next.delete(key);
    setParams(next, { replace: true });
  };

  // Keep the search box in the URL too, so results can be shared
  React.useEffect(() => {
    if ((params.get('search') || '') !== q) setParam('search', q);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [q]);

  const list = usePaged<Course>(
    (skip, limit) =>
      getCourses({
        search: q || undefined,
        unit: unit || undefined,
        level: level || undefined,
        is_lab: type === 'lab' ? true : type === 'lecture' ? false : undefined,
        skip,
        limit,
      }),
    [q, unit, level, type]
  );

  const filtered = Boolean(q || unit || level || type);

  return (
    <div>
      <PageHeader
        back={unit ? { to: `/units?unit=${encodeURIComponent(unit)}`, label: 'Departments' } : { to: '/', label: 'Home' }}
        title={unit ? `${short(unit)} Courses` : 'Courses'}
        description="Every course in the GIKI catalog, from the 2025 prospectus, department pages and CourseHub."
      />

      <FilterBar
        summary={
          !list.loading &&
          `${list.total.toLocaleString()} ${list.total === 1 ? 'course' : 'courses'}${filtered ? ' match' : ''}`
        }
      >
        <SearchInput value={search} onChange={setSearch} placeholder="Search by code, title or topic" />
        <Select value={unit} onChange={(e) => setParam('unit', e.target.value)} aria-label="Department">
          <option value="">All departments</option>
          {units.map((u) => (
            <option key={u.id} value={u.id}>
              {u.short} · {u.name}
            </option>
          ))}
        </Select>
        <Select value={level} onChange={(e) => setParam('level', e.target.value)} aria-label="Level">
          <option value="">All levels</option>
          <option value="undergraduate">Undergraduate</option>
          <option value="graduate">Graduate</option>
        </Select>
        <Select value={type} onChange={(e) => setParam('type', e.target.value)} aria-label="Type">
          <option value="">Lectures and labs</option>
          <option value="lecture">Lectures</option>
          <option value="lab">Labs</option>
        </Select>
      </FilterBar>

      {list.error && <ErrorMessage message={list.error} onRetry={list.reload} />}
      {list.loading ? (
        <LoadingSpinner message="Loading courses…" />
      ) : list.items.length === 0 ? (
        <EmptyState title="No courses match" description="Try a different search or clear a filter." />
      ) : (
        <>
          <ul className="list">
            {list.items.map((c) => (
              <li key={c.code}>
                <Link to={`/courses/${encodeURIComponent(c.code)}`} className="list-row flex items-baseline gap-4">
                  <span className="inline-flex items-center justify-center font-mono text-xs font-semibold px-2 py-0.5 rounded-md bg-accent-50 text-accent-800 border border-accent-200 w-24 shrink-0">
                    {c.code}
                  </span>
                  <span className="flex-1 min-w-0">
                    <span className="block text-navy-900 font-medium">{c.name || c.title}</span>
                    {c.description && (
                      <span className="block text-sm text-slate-500 truncate mt-0.5">{c.description}</span>
                    )}
                  </span>
                  <span className="hidden sm:flex items-center gap-2 shrink-0 text-xs">
                    {c.level === 'graduate' && (
                      <span className="badge bg-gold-50 text-gold-800 border border-gold-200">Graduate</span>
                    )}
                    <span className="badge bg-slate-100 text-slate-700 font-mono">
                      {c.credits || (c.credit_hours != null ? `${c.credit_hours} cr` : '—')}
                    </span>
                    <span className="badge bg-accent-50 text-accent-800 border border-accent-100">
                      {short(c.unit)}
                    </span>
                  </span>
                </Link>
              </li>
            ))}
          </ul>
          <ShowMore shown={list.items.length} total={list.total} onMore={list.more} loading={list.loadingMore} />
        </>
      )}
    </div>
  );
};

export default CoursesPage;
