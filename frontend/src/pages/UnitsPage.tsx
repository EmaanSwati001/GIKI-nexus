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
                className={`panel scroll-mt-20 ${u.parent ? 'border-l-4 border-l-accent-200' : ''} ${focus === u.id ? 'ring-2 ring-accent-500' : ''}`}
              >
                <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
                  <h2 className="section-title">{u.name}</h2>
                  <span className="text-sm text-slate-500">
                    {u.short}
                    {u.faculty_count ? ` · ${u.faculty_count} faculty` : ''}
                  </span>
                </div>
                {parentUnit && (
                  <p className="mt-0.5 text-xs text-slate-500">
                    Department under {parentUnit.short || parentUnit.name}
                  </p>
                )}
                {head && <p className="mt-1 text-sm text-slate-600">{head}</p>}
                {u.description && <p className="mt-3 text-slate-700 line-clamp-3">{u.description}</p>}

                {unitPrograms.length > 0 && (
                  <p className="mt-3 text-sm text-slate-600">
                    <span className="text-slate-500">Programs: </span>
                    {unitPrograms.map((p, i) => (
                      <React.Fragment key={p.id}>
                        {i > 0 && ', '}
                        <Link to={`/programs/${encodeURIComponent(p.id)}`} className="link">
                          {p.name}
                        </Link>
                      </React.Fragment>
                    ))}
                  </p>
                )}

                <div className="mt-4 flex flex-wrap gap-x-5 gap-y-2 text-sm">
                  <Link to={`/courses?unit=${encodeURIComponent(u.id)}`} className="link">Courses</Link>
                  <Link to={`/faculty?unit=${encodeURIComponent(u.id)}`} className="link">Faculty</Link>
                  {u.website && (
                    <a href={u.website} target="_blank" rel="noopener noreferrer" className="link inline-flex items-center gap-1">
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
