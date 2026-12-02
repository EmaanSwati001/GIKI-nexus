import React, { useState, useEffect } from 'react';
import { PageHeader } from '../components/ui/Page';
import { Link, useSearchParams } from 'react-router-dom';
import {
  ExternalLink,
  BookOpen,
  Search,
  ChevronRight,
  FolderOpen,
  Layers,
} from 'lucide-react';
import { searchCourseHubResources } from '../services/api';
import { CourseHubResource } from '../types';
import SearchInput from '../components/ui/SearchInput';
import Badge from '../components/ui/Badge';
import LoadingSpinner from '../components/ui/LoadingSpinner';
import EmptyState from '../components/ui/EmptyState';
import ErrorMessage from '../components/ui/ErrorMessage';

export const CourseHubPage: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const initialQuery = searchParams.get('q') || '';
  const initialFaculty = searchParams.get('faculty') || '';

  const [query, setQuery] = useState(initialQuery);
  const [faculty, setFaculty] = useState(initialFaculty);
  const [faculties, setFaculties] = useState<string[]>([]);
  const [items, setItems] = useState<CourseHubResource[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [page, setPage] = useState(0);
  const PAGE_SIZE = 24;

  const loadResources = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await searchCourseHubResources({
        q: query.trim() || undefined,
        faculty: faculty || undefined,
        skip: page * PAGE_SIZE,
        limit: PAGE_SIZE,
      });
      setItems(res.items);
      setTotal(res.total);
      if (res.faculties && res.faculties.length > 0) {
        setFaculties(res.faculties);
      }
    } catch (err: any) {
      setError(err.message || 'Failed to load CourseHub resource snapshot');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadResources();
  }, [query, faculty, page]);

  const handleQueryChange = (val: string) => {
    setQuery(val);
    setPage(0);
    const next = new URLSearchParams(searchParams);
    if (val.trim()) next.set('q', val.trim());
    else next.delete('q');
    setSearchParams(next);
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="CourseHub resources"
        description="Find a course’s page on GIKI CourseHub, the student-run site with past papers, notes and slides. CourseHub is a separate site; GIKI Nexus only links to it."
        back={{ to: '/courses', label: 'Courses' }}
        actions={
          <a href="https://www.gikicoursehub.app/courses" target="_blank" rel="noopener noreferrer" className="btn-secondary">
            Open CourseHub <ExternalLink className="w-4 h-4" />
          </a>
        }
      />

      {/* Search & Filter */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        <div className="sm:col-span-2">
          <SearchInput
            value={query}
            onChange={handleQueryChange}
            placeholder="Search by topic, acronym, or code (e.g. NLP, Machine Learning, CS221)..."
          />
        </div>
        <div>
          <select
            value={faculty}
            onChange={(e) => {
              setFaculty(e.target.value);
              setPage(0);
            }}
            className="input-field text-sm py-2 cursor-pointer"
          >
            <option value="">All Faculties</option>
            {faculties.map((f) => (
              <option key={f} value={f}>
                {f}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Quick topic pills */}
      <div className="flex flex-wrap items-center gap-2 text-sm">
        <span className="text-slate-400 font-medium">Try any topic:</span>
        {['NLP', 'Machine Learning', 'Thermodynamics', 'Signals & Systems', 'CFD', 'SQL', 'Data Structures', 'Finance', 'Calculus'].map((tag) => (
          <button
            key={tag}
            type="button"
            onClick={() => handleQueryChange(tag)}
            className="px-2.5 py-1 rounded-md bg-white border border-slate-200 text-slate-700 hover:border-sky-300 hover:bg-sky-50 transition-colors"
          >
            {tag}
          </button>
        ))}
      </div>

      {/* Results */}
      {loading ? (
        <LoadingSpinner message="Searching CourseHub catalog snapshot..." />
      ) : error ? (
        <ErrorMessage message={error} onRetry={loadResources} />
      ) : items.length === 0 ? (
        <EmptyState
          icon={Search}
          title="No matching CourseHub courses found"
          description="Try another course code, full subject name, or acronym."
          action={{
            label: 'Clear Search',
            onClick: () => {
              setQuery('');
              setFaculty('');
              setSearchParams({});
            },
          }}
        />
      ) : (
        <div className="space-y-4">
          <p className="text-sm text-slate-500">{total.toLocaleString()} CourseHub entries</p>

          <ul className="list">
            {items.map((res) => (
              <li key={res.id} className="flex items-baseline gap-4 px-4 py-3">
                <span className="code w-20 shrink-0">{res.code}</span>
                <span className="flex-1 min-w-0">
                  <span className="block text-slate-900">
                    {res.nexus_course_code ? (
                      <Link to={`/courses/${encodeURIComponent(res.nexus_course_code)}`} className="hover:text-accent-700">
                        {res.name}
                      </Link>
                    ) : (
                      res.name
                    )}
                  </span>
                  <span className="block text-sm text-slate-500 truncate">
                    {[res.program_name, res.semester ? `semester ${res.semester}` : '', res.alt_code ? `also listed as ${res.alt_code}` : '']
                      .filter(Boolean)
                      .join(' · ')}
                  </span>
                </span>
                <a
                  href={res.coursehub_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="link text-sm inline-flex items-center gap-1 shrink-0"
                  aria-label={`Open ${res.code} on CourseHub`}
                >
                  CourseHub <ExternalLink className="w-3 h-3" />
                </a>
              </li>
            ))}
          </ul>

          {total > PAGE_SIZE && (
            <div className="flex items-center justify-between pt-4 border-t border-slate-200/80 text-sm text-slate-500">
              <span>
                Page {page + 1} of {Math.ceil(total / PAGE_SIZE)} ({total} results)
              </span>
              <div className="flex items-center gap-2">
                <button
                  disabled={page === 0}
                  onClick={() => setPage((p) => Math.max(0, p - 1))}
                  className="btn-secondary text-sm py-1 px-3 disabled:opacity-40"
                >
                  Previous
                </button>
                <button
                  disabled={(page + 1) * PAGE_SIZE >= total}
                  onClick={() => setPage((p) => p + 1)}
                  className="btn-secondary text-sm py-1 px-3 disabled:opacity-40"
                >
                  Next
                </button>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default CourseHubPage;
