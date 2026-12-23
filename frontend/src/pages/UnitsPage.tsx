import React, { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { ExternalLink } from 'lucide-react';
import { getPrograms, getUnits } from '../services/api';
import { PageHeader } from '../components/ui/Page';
import LoadingSpinner from '../components/ui/LoadingSpinner';
import ErrorMessage from '../components/ui/ErrorMessage';
import type { Program, Unit } from '../types';

function headName(head: Unit['head']): string | null {
  if (!head) return null;
  return typeof head === 'string' ? head : `${head.name} (${head.title})`;
}

export const UnitsPage: React.FC = () => {
  const [params] = useSearchParams();
  const focus = params.get('unit');
  const [units, setUnits] = useState<Unit[]>([]);
  const [programs, setPrograms] = useState<Program[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    setLoading(true);
    setError(null);
    Promise.all([getUnits(), getPrograms()])
      .then(([u, p]) => {
        setUnits(u);
        setPrograms(p);
      })
      .catch((e) => setError(e.message || 'Could not load departments.'))
      .finally(() => setLoading(false));
  };
  useEffect(load, []);

  useEffect(() => {
    if (!loading && focus) document.getElementById(`unit-${focus}`)?.scrollIntoView({ block: 'start' });
  }, [loading, focus]);

  // Faculties first, each followed by its departments
  const ordered = [
    ...units.filter((u) => !u.parent).flatMap((u) => [u, ...units.filter((d) => d.parent === u.id)]),
    ...units.filter((u) => u.parent && !units.some((p) => p.id === u.parent)),
  ];

  return (
    <div>
      <PageHeader
        back={{ to: '/', label: 'Home' }}
        title="Departments"
        description="GIKI's faculties and departments, with their programs, courses and people."
      />
      {error && <ErrorMessage message={error} onRetry={load} />}
      {loading ? (
        <LoadingSpinner message="Loading departments…" />
      ) : (
        <div className="space-y-4">
          {ordered.map((u) => {
            const unitPrograms = programs.filter((p) => (p.unit_id || (p as any).unit) === u.id);
            const head = headName(u.head);
            const parentUnit = u.parent ? units.find((p) => p.id === u.parent) : undefined;
            return (
              <article
                key={u.id}
                id={`unit-${u.id}`}
                className={`panel scroll-mt-20 border-t-4 transition-all hover:shadow-card-hover ${
                  u.parent ? 'border-t-gold-400' : 'border-t-accent-600'
                } ${focus === u.id ? 'ring-2 ring-accent-500' : ''}`}
              >
                <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2">
                  <h2 className="section-title text-navy-900">{u.name}</h2>
                  <div className="flex items-center gap-2 shrink-0">
                    <span className={`badge ${u.parent ? 'bg-gold-50 text-gold-800 border border-gold-200' : 'bg-accent-50 text-accent-800 border border-accent-200'}`}>
                      {u.short}
                    </span>
                    {u.faculty_count ? (
                      <span className="badge bg-slate-100 text-slate-700">
                        {u.faculty_count} faculty
                      </span>
                    ) : null}
                  </div>
                </div>
                {parentUnit && (
                  <p className="mt-1 text-xs font-medium text-gold-700">
                    Department under {parentUnit.short || parentUnit.name}
                  </p>
                )}
                {head && <p className="mt-1 text-sm font-medium text-slate-600">{head}</p>}
                {u.description && <p className="mt-3 text-slate-700 leading-relaxed line-clamp-3">{u.description}</p>}

                {unitPrograms.length > 0 && (
                  <div className="mt-4">
                    <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 block mb-1.5">
                      Programs
                    </span>
                    <div className="flex flex-wrap gap-1.5">
                      {unitPrograms.map((p) => (
                        <Link
                          key={p.id}
                          to={`/programs/${encodeURIComponent(p.id)}`}
                          className="tag hover:bg-accent-100 hover:border-accent-200 transition-colors"
                        >
                          {p.name}
                        </Link>
                      ))}
                    </div>
                  </div>
                )}

                <div className="mt-5 pt-3 border-t border-slate-100 flex flex-wrap gap-2 text-sm">
                  <Link
                    to={`/courses?unit=${encodeURIComponent(u.id)}`}
                    className="btn-secondary text-xs py-1.5 px-3"
                  >
                    Browse Courses
                  </Link>
                  <Link
                    to={`/faculty?unit=${encodeURIComponent(u.id)}`}
                    className="btn-secondary text-xs py-1.5 px-3"
                  >
                    View Faculty
                  </Link>
                  {u.website && (
                    <a
                      href={u.website}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="btn-ghost text-xs py-1.5 px-3 inline-flex items-center gap-1 ml-auto"
                    >
                      giki.edu.pk <ExternalLink className="w-3 h-3" />
                    </a>
                  )}
                </div>
              </article>
            );
          })}
        </div>
      )}
    </div>
  );
};

export default UnitsPage;
