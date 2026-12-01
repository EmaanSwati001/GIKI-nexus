import React, { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { getResearchAreas } from '../services/api';
import { useUnits } from '../hooks/useUnits';
import { usePaged, useDebounced } from '../hooks/usePaged';
import { PageHeader, FilterBar, ShowMore, Select } from '../components/ui/Page';
import SearchInput from '../components/ui/SearchInput';
import LoadingSpinner from '../components/ui/LoadingSpinner';
import ErrorMessage from '../components/ui/ErrorMessage';
import EmptyState from '../components/ui/EmptyState';
import type { ResearchArea } from '../types';

export const ResearchAreasPage: React.FC = () => {
  const [params, setParams] = useSearchParams();
  const { units, short } = useUnits();
  const [search, setSearch] = useState(params.get('search') || '');
  const [unit, setUnit] = useState(params.get('unit') || '');
  const q = useDebounced(search.trim());

  useEffect(() => {
    const next = new URLSearchParams();
    if (q) next.set('search', q);
    if (unit) next.set('unit', unit);
    setParams(next, { replace: true });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [q, unit]);

  const list = usePaged<ResearchArea>(
    (skip, limit) => getResearchAreas({ search: q || undefined, unit: unit || undefined, skip, limit }),
    [q, unit],
    60
  );

  return (
    <div>
      <PageHeader
        title="Research"
        description="Research topics drawn from faculty profiles, with the people working on each."
        actions={
          <Link to="/graph" className="btn-secondary">
            Open knowledge graph
          </Link>
        }
      />

      <FilterBar summary={!list.loading && `${list.total.toLocaleString()} topics, most-researched first`}>
        <SearchInput value={search} onChange={setSearch} placeholder="Search topics, e.g. robotics or NLP" />
        <Select value={unit} onChange={(e) => setUnit(e.target.value)} aria-label="Department">
          <option value="">All departments</option>
          {units.map((u) => (
            <option key={u.id} value={u.id}>
              {u.short} · {u.name}
            </option>
          ))}
        </Select>
      </FilterBar>

      {list.error && <ErrorMessage message={list.error} onRetry={list.reload} />}
      {list.loading ? (
        <LoadingSpinner message="Loading research topics…" />
      ) : list.items.length === 0 ? (
        <EmptyState title="No topics match" description="Try a broader term." />
      ) : (
        <>
          <ul className="list">
            {list.items.map((a) => {
              const unitIds: string[] = (a as any).units || a.unit_ids || [];
              const count = a.faculty_count || 0;
              return (
                <li key={a.id}>
                  <Link to={`/faculty?research_area=${encodeURIComponent(a.id)}`} className="list-row flex items-baseline gap-4">
                    <span className="flex-1 min-w-0 font-medium text-slate-900">{a.label || a.name}</span>
                    <span className="hidden sm:block text-sm text-slate-500 truncate max-w-[14rem]">
                      {unitIds.map((u) => short(u)).join(', ')}
                    </span>
                    <span className="text-sm text-slate-500 w-24 text-right shrink-0">
                      {count} {count === 1 ? 'person' : 'people'}
                    </span>
                  </Link>
                </li>
              );
            })}
          </ul>
          <ShowMore shown={list.items.length} total={list.total} onMore={list.more} loading={list.loadingMore} />
        </>
      )}
    </div>
  );
};

export default ResearchAreasPage;
