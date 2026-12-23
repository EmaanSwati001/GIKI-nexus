import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { searchAcademic } from '../services/api';
import { PageHeader, Section } from '../components/ui/Page';
import SearchInput from '../components/ui/SearchInput';
import LoadingSpinner from '../components/ui/LoadingSpinner';
import ErrorMessage from '../components/ui/ErrorMessage';
import EmptyState from '../components/ui/EmptyState';

const GROUPS: { type: string; title: string }[] = [
  { type: 'course', title: 'Courses' },
  { type: 'faculty', title: 'Faculty' },
  { type: 'research_area', title: 'Research topics' },
  { type: 'program', title: 'Programs' },
  { type: 'unit', title: 'Departments' },
];

function linkFor(r: any): string {
  const id = encodeURIComponent(r.id);
  switch (r.entity_type) {
    case 'course':
      return `/courses/${id}`;
    case 'faculty':
      return `/faculty/${id}`;
    case 'program':
      return `/programs/${id}`;
    case 'research_area':
      return `/faculty?research_area=${id}`;
    case 'unit':
      return `/units?unit=${id}`;
    default:
      return '/';
  }
}

export const SearchResultsPage: React.FC = () => {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const q = params.get('q') || '';
  const [query, setQuery] = useState(q);
  const [results, setResults] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setQuery(q);
    if (!q.trim()) {
      setResults([]);
      return;
    }
    setLoading(true);
    setError(null);
    searchAcademic(q.trim(), 60)
      .then(setResults)
      .catch((e) => setError(e.message || 'Search failed.'))
      .finally(() => setLoading(false));
  }, [q]);

  const submit = () => query.trim() && navigate(`/search?q=${encodeURIComponent(query.trim())}`);

  return (
    <div>
      <PageHeader back={{ to: '/', label: 'Home' }} title={q ? `Results for “${q}”` : 'Search'} />
      <div className="mb-8 flex gap-2 max-w-2xl">
        <SearchInput value={query} onChange={setQuery} onSubmit={submit} placeholder="Search courses, faculty, research…" autoFocus={!q} />
        <button onClick={submit} className="btn-primary">
          Search
        </button>
      </div>

      {error && <ErrorMessage message={error} />}
      {loading ? (
        <LoadingSpinner message="Searching…" />
      ) : q && results.length === 0 && !error ? (
        <EmptyState title="Nothing found" description="Check the spelling, or try a course code or a broader topic." />
      ) : (
        GROUPS.map(({ type, title }) => {
          const group = results.filter((r) => r.entity_type === type);
          if (!group.length) return null;
          return (
            <Section key={type} title={`${title} (${group.length})`}>
              <ul className="list">
                {group.map((r) => (
                  <li key={`${type}-${r.id}`}>
                    <Link to={linkFor(r)} className="list-row block">
                      <span className="block font-medium text-slate-900">{r.title}</span>
                      {r.subtitle && <span className="block text-sm text-slate-500 truncate">{r.subtitle}</span>}
                    </Link>
                  </li>
                ))}
              </ul>
            </Section>
          );
        })
      )}
    </div>
  );
};

export default SearchResultsPage;
