import React, { useState, useEffect } from 'react';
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
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 border-b border-slate-200/80 pb-5">
        <div>
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-400">
            <FolderOpen className="w-3.5 h-3.5 text-sky-600" />
            <span>Read-Only CourseHub Resource Discovery</span>
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 mt-1">
            CourseHub Resource Links
          </h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Search any GIKI course or topic (e.g. NLP, ML, DSA, OS, CS101) to jump directly to its CourseHub page for past papers, notes, and slides.
          </p>
        </div>

        <a
          href="https://www.gikicoursehub.app/courses"
          target="_blank"
          rel="noopener noreferrer"
          className="btn-secondary text-xs py-1.5 px-3 inline-flex items-center gap-1.5 flex-shrink-0"
        >
          <span>Browse CourseHub</span>
          <ExternalLink className="w-3.5 h-3.5" />
        </a>
      </div>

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
            className="input-field text-xs py-2 cursor-pointer"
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
      <div className="flex flex-wrap items-center gap-2 text-xs">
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
          <div className="text-xs text-slate-500">
            Showing {items.length} of {total} CourseHub course entries
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {items.map((res) => (
              <div
                key={res.id}
                className="card card-hover p-5 flex flex-col justify-between group"
              >
                <div>
                  <div className="flex items-center justify-between gap-2 mb-2 flex-wrap">
                    <div className="flex items-center gap-1.5 flex-wrap">
                      <span className="font-mono text-xs font-bold text-slate-900 bg-slate-100 px-2 py-0.5 rounded border border-slate-200">
                        {res.code}
                      </span>
                      {res.alt_code && (
                        <span className="font-mono text-[10px] text-slate-500 bg-slate-50 px-1.5 py-0.5 rounded border border-slate-200">
                          alt: {res.alt_code}
                        </span>
                      )}
                      <Badge variant="sky" size="sm">
                        {res.faculty}
                      </Badge>
                    </div>
                    {res.semester && (
                      <span className="text-[10px] font-semibold text-slate-400">
                        Sem {res.semester}
                      </span>
                    )}
                  </div>

                  <h3 className="text-sm font-bold text-slate-900 line-clamp-2">
                    {res.name}
                  </h3>

                  {res.program_name && (
                    <p className="text-[11px] text-slate-500 mt-1">
                      {res.program_name}
                    </p>
                  )}
                </div>

                <div className="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between gap-2">
                  {res.nexus_course_code ? (
                    <Link
                      to={`/courses/${encodeURIComponent(res.nexus_course_code)}`}
                      className="text-xs font-medium text-slate-600 hover:text-sky-700 inline-flex items-center gap-1"
                    >
                      <BookOpen className="w-3.5 h-3.5" />
                      <span>Syllabus</span>
                    </Link>
                  ) : (
                    <span className="text-[11px] text-slate-400">CourseHub catalog</span>
                  )}

                  <a
                    href={res.coursehub_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="btn-primary text-xs py-1.5 px-3 inline-flex items-center gap-1.5"
                  >
                    <span>Open Resources</span>
                    <ExternalLink className="w-3 h-3" />
                  </a>
                </div>
              </div>
            ))}
          </div>

          {total > PAGE_SIZE && (
            <div className="flex items-center justify-between pt-4 border-t border-slate-200/80 text-xs text-slate-500">
              <span>
                Page {page + 1} of {Math.ceil(total / PAGE_SIZE)} ({total} results)
              </span>
              <div className="flex items-center gap-2">
                <button
                  disabled={page === 0}
                  onClick={() => setPage((p) => Math.max(0, p - 1))}
                  className="btn-secondary text-xs py-1 px-3 disabled:opacity-40"
                >
                  Previous
                </button>
                <button
                  disabled={(page + 1) * PAGE_SIZE >= total}
                  onClick={() => setPage((p) => p + 1)}
                  className="btn-secondary text-xs py-1 px-3 disabled:opacity-40"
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
