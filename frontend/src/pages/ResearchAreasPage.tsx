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
        back={{ to: '/', label: 'Home' }}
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
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3.5">
            {list.items.map((a) => {
              const unitIds: string[] = (a as any).units || a.unit_ids || [];
              const count = a.faculty_count || 0;
              return (
                <Link
                  key={a.id}
                  to={`/faculty?research_area=${encodeURIComponent(a.id)}`}
                  className="card-hover p-4 border-t-4 border-t-accent-600 flex flex-col justify-between gap-3 group"
                >
                  <div>
                    <h3 className="font-medium text-navy-900 group-hover:text-accent-700 transition-colors leading-snug">
                      {a.label || a.name}
                    </h3>
                  </div>
                  <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-slate-100">
                    <div className="flex flex-wrap gap-1 min-w-0">
                      {unitIds.slice(0, 3).map((u) => (
                        <span key={u} className="badge bg-accent-50 text-accent-800 border border-accent-100">
                          {short(u)}
                        </span>
                      ))}
                      {unitIds.length > 3 && (
                        <span className="badge bg-slate-100 text-slate-600">+{unitIds.length - 3}</span>
                      )}
                    </div>
                    <span className="badge bg-gold-50 text-gold-800 border border-gold-200 shrink-0">
                      {count} {count === 1 ? 'faculty' : 'faculty'}
                    </span>
                  </div>
                </Link>
              );
            })}
          </div>
          <ShowMore shown={list.items.length} total={list.total} onMore={list.more} loading={list.loadingMore} />
        </>
      )}
    </div>
  );
};

export default ResearchAreasPage;
