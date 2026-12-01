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
              <ul className="list">
                {group.map((p) => {
                  const unitId = p.unit_id || (p as any).unit;
                  return (
                    <li key={p.id}>
                      <Link to={`/programs/${encodeURIComponent(p.id)}`} className="list-row flex items-baseline gap-4">
                        <span className="flex-1 min-w-0">
                          <span className="block font-medium text-slate-900">{p.name}</span>
                          <span className="block text-sm text-slate-500 truncate" title={name(unitId)}>
                            {name(unitId)}
                          </span>
                        </span>
                        <span className="hidden sm:block text-sm text-slate-500 shrink-0 text-right">
                          {level === 'BS' && p.course_count ? `${p.course_count} courses in roadmap` : ''}
                          {level !== 'BS' && p.specializations?.length ? `${p.specializations.length} specializations` : ''}
                        </span>
                        <span className="text-sm text-slate-500 w-12 text-right shrink-0">{short(unitId)}</span>
                      </Link>
                    </li>
                  );
                })}
              </ul>
            </Section>
          );
        })
      )}
    </div>
  );
};

export default ProgramsPage;
