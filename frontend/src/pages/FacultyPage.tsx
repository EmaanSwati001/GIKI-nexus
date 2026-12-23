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
        back={unit ? { to: `/units?unit=${encodeURIComponent(unit)}`, label: 'Departments' } : undefined}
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
          <ul className="list">
            {list.items.map((f) => {
              const pubs = f.publication_count_on_profile ?? f.publications_count;
              return (
                <li key={f.id}>
                  <Link to={`/faculty/${encodeURIComponent(f.id)}`} className="list-row flex items-center gap-4">
                    <Avatar name={f.name} src={f.photo_url} />
                    <span className="flex-1 min-w-0">
                      <span className="block font-medium text-slate-900">{f.name}</span>
                      <span className="block text-sm text-slate-500 truncate">
                        {[f.designation, (f.units || []).map((u) => short(u)).join(', ')].filter(Boolean).join(' · ')}
                      </span>
                      {f.research_interests?.length > 0 && (
                        <span className="block text-sm text-slate-600 truncate">{f.research_interests.slice(0, 4).join(' · ')}</span>
                      )}
                    </span>
                    <span className="hidden sm:block text-right text-sm text-slate-500 shrink-0 w-28">
                      {pubs ? `${pubs} publications` : ''}
                      {!f.verified && <span className="block text-amber-700">Profile incomplete</span>}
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

export default FacultyPage;
