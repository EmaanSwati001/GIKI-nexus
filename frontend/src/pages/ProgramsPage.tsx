import React, { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { getPrograms } from '../services/api';
import { useUnits } from '../hooks/useUnits';
import { PageHeader, Section, FilterBar, Select } from '../components/ui/Page';
import LoadingSpinner from '../components/ui/LoadingSpinner';
import ErrorMessage from '../components/ui/ErrorMessage';
import type { Program } from '../types';

const LEVELS: { level: 'BS' | 'MS' | 'PhD'; title: string }[] = [
  { level: 'BS', title: 'Undergraduate (BS)' },
  { level: 'MS', title: "Master's (MS)" },
  { level: 'PhD', title: 'Doctoral (PhD)' },
];

export const ProgramsPage: React.FC = () => {
  const { units, short, name } = useUnits();
  const [programs, setPrograms] = useState<Program[]>([]);
  const [unit, setUnit] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    setLoading(true);
    setError(null);
    getPrograms()
      .then(setPrograms)
      .catch((e) => setError(e.message || 'Could not load programs.'))
      .finally(() => setLoading(false));
  };
  useEffect(load, []);

  const shown = useMemo(
    () => programs.filter((p) => !unit || (p.unit_id || (p as any).unit) === unit),
    [programs, unit]
  );

  return (
    <div>
      <PageHeader
        back={{ to: '/', label: 'Home' }}
        title="Programs"
        description="Undergraduate and graduate degrees offered by GIKI's faculties and departments."
      />

      <FilterBar summary={!loading && `${shown.length} programs`}>
        <Select value={unit} onChange={(e) => setUnit(e.target.value)} aria-label="Department">
          <option value="">All departments</option>
          {units.map((u) => (
            <option key={u.id} value={u.id}>
              {u.short} · {u.name}
            </option>
          ))}
        </Select>
      </FilterBar>

      {error && <ErrorMessage message={error} onRetry={load} />}
      {loading ? (
        <LoadingSpinner message="Loading programs…" />
      ) : (
        LEVELS.map(({ level, title }) => {
          const group = shown.filter((p) => (p.level || p.degree_level || 'BS') === level);
          if (!group.length) return null;
          return (
            <Section key={level} title={title}>
              <div className="grid md:grid-cols-2 gap-3.5">
                {group.map((p) => {
                  const unitId = p.unit_id || (p as any).unit;
                  const topBorder =
                    level === 'BS' ? 'border-t-accent-600' : level === 'MS' ? 'border-t-gold-500' : 'border-t-navy-700';
                  return (
                    <Link
                      key={p.id}
                      to={`/programs/${encodeURIComponent(p.id)}`}
                      className={`card-hover p-4 border-t-4 ${topBorder} flex flex-col justify-between gap-3 group`}
                    >
                      <div>
                        <span className="block font-semibold text-navy-900 group-hover:text-accent-700 transition-colors leading-snug">
                          {p.name}
                        </span>
                        <span className="block text-xs text-slate-500 mt-1 truncate" title={name(unitId)}>
                          {name(unitId)}
                        </span>
                      </div>
                      <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-slate-100">
                        <span className="badge bg-accent-50 text-accent-800 border border-accent-100">
                          {short(unitId)}
                        </span>
                        <span className="text-xs font-medium text-slate-600">
                          {level === 'BS' && p.course_count ? (
                            <span className="badge bg-gold-50 text-gold-800 border border-gold-200">
                              {p.course_count} courses
                            </span>
                          ) : null}
                          {level !== 'BS' && p.specializations?.length ? (
                            <span className="badge bg-slate-100 text-slate-700">
                              {p.specializations.length} specializations
                            </span>
                          ) : null}
                        </span>
                      </div>
                    </Link>
                  );
                })}
              </div>
            </Section>
          );
        })
      )}
    </div>
  );
};

export default ProgramsPage;
