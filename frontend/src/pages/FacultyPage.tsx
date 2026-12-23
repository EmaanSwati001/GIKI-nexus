import React, { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { getFaculty, getResearchAreaDetail } from '../services/api';
import { useUnits } from '../hooks/useUnits';
import { usePaged, useDebounced } from '../hooks/usePaged';
import { PageHeader, FilterBar, ShowMore, Select } from '../components/ui/Page';
import SearchInput from '../components/ui/SearchInput';
import LoadingSpinner from '../components/ui/LoadingSpinner';
import ErrorMessage from '../components/ui/ErrorMessage';
import EmptyState from '../components/ui/EmptyState';
import type { Faculty } from '../types';

export const Avatar: React.FC<{ name: string; src?: string; size?: number }> = ({ name, src, size = 40 }) => {
  // Initials show until the photo has loaded (giki.edu.pk images can be slow or blocked)
  const [loaded, setLoaded] = useState(false);
  const [failed, setFailed] = useState(false);
  const initials = name
    .replace(/^(Prof\.|Dr\.|Engr\.|Mr\.|Ms\.|Mrs\.)\s*/g, '')
    .split(/\s+/)
    .filter(Boolean)
    .map((w) => w[0])
    .slice(0, 2)
    .join('')
    .toUpperCase();
  return (
    <span
      style={{ width: size, height: size }}
      className="relative rounded-full bg-slate-100 text-slate-600 grid place-items-center text-xs font-semibold shrink-0 overflow-hidden"
      aria-hidden
    >
      {initials}
      {src && !failed && (
        <img
          src={src}
          alt=""
          loading="lazy"
          onLoad={() => setLoaded(true)}
          onError={() => setFailed(true)}
          className={`absolute inset-0 w-full h-full object-cover transition-opacity ${loaded ? 'opacity-100' : 'opacity-0'}`}
        />
      )}
    </span>
  );
};

export const FacultyPage: React.FC = () => {
  const [params, setParams] = useSearchParams();
  const { units, short } = useUnits();
  const [search, setSearch] = useState(params.get('search') || '');
  const unit = params.get('unit') || '';
  const area = params.get('research_area') || '';
  const [areaLabel, setAreaLabel] = useState('');
  const q = useDebounced(search.trim());

  const setParam = (key: string, value: string) => {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value);
    else next.delete(key);
    setParams(next, { replace: true });
  };

  useEffect(() => {
    if ((params.get('search') || '') !== q) setParam('search', q);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [q]);

  useEffect(() => {
    if (!area) {
      setAreaLabel('');
      return;
    }
    getResearchAreaDetail(area)
      .then((a) => setAreaLabel(a.label || a.name || area))
      .catch(() => setAreaLabel(area));
  }, [area]);

  const list = usePaged<Faculty>(
    (skip, limit) =>
      getFaculty({ search: q || undefined, unit: unit || undefined, research_area: area || undefined, skip, limit }),
    [q, unit, area]
  );

  return (
    <div>
      <PageHeader
        back={unit ? { to: `/units?unit=${encodeURIComponent(unit)}`, label: 'Departments' } : { to: '/', label: 'Home' }}
        title={unit ? `${short(unit)} Faculty` : 'Faculty'}
        description="Faculty listed on giki.edu.pk, with their research interests and publications."
      />

      {area && (
        <p className="mb-4 text-sm text-slate-600">
          Researching <span className="font-medium text-slate-900">{areaLabel || '…'}</span>
          {' · '}
          <button onClick={() => setParam('research_area', '')} className="link">
            Show everyone
          </button>
        </p>
      )}

      <FilterBar summary={!list.loading && `${list.total.toLocaleString()} ${list.total === 1 ? 'person' : 'people'}`}>
        <SearchInput value={search} onChange={setSearch} placeholder="Search by name or research interest" />
        <Select value={unit} onChange={(e) => setParam('unit', e.target.value)} aria-label="Department">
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
        <LoadingSpinner message="Loading faculty…" />
      ) : list.items.length === 0 ? (
        <EmptyState title="No one matches" description="Try a different name or topic." />
      ) : (
        <>
          <div className="grid md:grid-cols-2 gap-3.5">
            {list.items.map((f) => {
              const pubs = f.publication_count_on_profile ?? f.publications_count;
              return (
                <Link
                  key={f.id}
                  to={`/faculty/${encodeURIComponent(f.id)}`}
                  className="card-hover p-4 border-t-4 border-t-accent-600 flex items-start gap-4 group"
                >
                  <Avatar name={f.name} src={f.photo_url} size={48} />
                  <div className="flex-1 min-w-0">
                    <div className="flex items-start justify-between gap-2">
                      <span className="font-semibold text-navy-900 group-hover:text-accent-700 transition-colors leading-snug">
                        {f.name}
                      </span>
                      {pubs ? (
                        <span className="badge bg-gold-50 text-gold-800 border border-gold-200 shrink-0">
                          {pubs} pubs
                        </span>
                      ) : null}
                    </div>
                    {f.designation && (
                      <p className="text-xs font-medium text-slate-600 mt-0.5 truncate">{f.designation}</p>
                    )}
                    <div className="flex flex-wrap gap-1 mt-2">
                      {(f.units || []).map((u) => (
                        <span key={u} className="badge bg-accent-50 text-accent-800 border border-accent-100">
                          {short(u)}
                        </span>
                      ))}
                    </div>
                    {f.research_interests?.length > 0 && (
                      <div className="flex flex-wrap gap-1 mt-2">
                        {f.research_interests.slice(0, 3).map((ri) => (
                          <span key={ri} className="px-2 py-0.5 rounded bg-slate-100 text-slate-600 text-[11px] truncate max-w-[14rem]">
                            {ri}
                          </span>
                        ))}
                      </div>
                    )}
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

export default FacultyPage;
