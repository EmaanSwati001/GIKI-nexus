import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { getCourses, getProgramCurriculum, getProgramDetail } from '../services/api';
import { useSaved } from '../context/SavedContext';
import { useUnits } from '../hooks/useUnits';
import { PageHeader, Section, Facts } from '../components/ui/Page';
import SaveButton from '../components/ui/SaveButton';
import LoadingSpinner from '../components/ui/LoadingSpinner';
import ErrorMessage from '../components/ui/ErrorMessage';
import type { Course, Program } from '../types';

interface RoadmapCourse {
  code: string;
  name?: string;
  title?: string;
  credit_hours?: number;
  is_lab?: boolean;
}

const LEVEL_NAME: Record<string, string> = { BS: 'Bachelor of Science', MS: 'Master of Science', PhD: 'Doctor of Philosophy' };

/** "Semester 3 (Sophomore - Fall)" -> { n: 3, label: "Fall" } */
function parseSemester(key: string) {
  const n = Number(/Semester\s+(\d+)/i.exec(key)?.[1] || 0);
  const term = /(Fall|Spring|Summer)/i.exec(key)?.[1];
  return { n, label: term ? `Semester ${n} · ${term}` : `Semester ${n}` };
}

const SemesterTable: React.FC<{ title: string; courses: RoadmapCourse[] }> = ({ title, courses }) => {
  const credits = courses.reduce((sum, c) => sum + (c.credit_hours || 0), 0);
  return (
    <div className="card overflow-hidden">
      <div className="flex items-baseline justify-between px-4 py-2.5 border-b border-slate-200 bg-slate-50">
        <h3 className="text-sm font-medium text-slate-900">{title}</h3>
        <span className="text-xs text-slate-500">{credits ? `${credits} credits` : ''}</span>
      </div>
      <ul className="divide-y divide-slate-100">
        {courses.map((c) => (
          <li key={c.code}>
            <Link to={`/courses/${encodeURIComponent(c.code)}`} className="flex items-baseline gap-3 px-4 py-2 hover:bg-slate-50 text-sm">
              <span className="code w-16 shrink-0">{c.code}</span>
              <span className="flex-1 text-slate-800">{c.name || c.title}</span>
              <span className="text-slate-500">{c.credit_hours ?? ''}</span>
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
};

export const ProgramDetailPage: React.FC = () => {
  const { programId } = useParams<{ programId: string }>();
  const { addRecentlyViewed } = useSaved();
  const { name } = useUnits();
  const [program, setProgram] = useState<Program | null>(null);
  const [semesters, setSemesters] = useState<Record<string, RoadmapCourse[]>>({});
  const [gradCourses, setGradCourses] = useState<Course[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!programId) return;
    setLoading(true);
    setError(null);
    getProgramDetail(programId)
      .then(async (p) => {
        setProgram(p);
        addRecentlyViewed({ id: p.id, type: 'program', title: p.name, subtitle: name(p.unit_id), link: `/programs/${p.id}` });
        const level = p.level || p.degree_level || 'BS';
        if (level === 'BS') {
          const cur = await getProgramCurriculum(p.id).catch(() => null);
          setSemesters(cur?.semesters && !Array.isArray(cur.semesters) ? cur.semesters : {});
          setGradCourses([]);
        } else {
          const res = await getCourses({ unit: p.unit_id || (p as any).unit, level: 'graduate', limit: 200 }).catch(() => null);
          setGradCourses(res?.items || []);
          setSemesters({});
        }
      })
      .catch((e) => setError(e.message || 'Program not found.'))
      .finally(() => setLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [programId]);

  if (loading) return <LoadingSpinner message="Loading program…" />;
  if (error || !program)
    return (
      <div>
        <PageHeader title="Program not found" back={{ to: '/programs', label: 'Programs' }} />
        <ErrorMessage message={error || 'This program is not in the catalog.'} />
      </div>
    );

  const level = program.level || program.degree_level || 'BS';
  const unitId = program.unit_id || (program as any).unit;
  const keys = Object.keys(semesters).sort((a, b) => parseSemester(a).n - parseSemester(b).n);
  const years = [1, 2, 3, 4].map((y) => keys.filter((k) => Math.ceil(parseSemester(k).n / 2) === y)).filter((k) => k.length);
  const totalCourses = keys.reduce((n, k) => n + semesters[k].length, 0);
  const totals = program.total_credit_hours_reported;

  return (
    <div>
      <PageHeader
        back={{ to: '/programs', label: 'Programs' }}
        eyebrow={LEVEL_NAME[level] || level}
        title={program.name}
        actions={<SaveButton item={{ id: program.id, type: 'program', title: program.name, subtitle: name(unitId), link: `/programs/${program.id}` }} />}
      >
        <Facts
          className="mt-6"
          items={[
            { label: 'Offered by', value: unitId ? <Link to={`/units?unit=${unitId}`} className="link">{name(unitId)}</Link> : null },
            { label: 'Duration', value: program.duration_years ? `${program.duration_years} years` : null },
            {
              label: 'Total credits',
              value: program.total_credit_hours
                ? program.total_credit_hours
                : totals?.length
                ? `${totals.map((t) => t.credit_hours).join(' or ')} (department pages disagree)`
                : null,
            },
            { label: 'Courses in roadmap', value: totalCourses || null },
          ]}
        />
      </PageHeader>

      {program.description && (
        <Section title="Overview">
          <p className="text-slate-700 leading-relaxed max-w-3xl">{program.description}</p>
          {program.description_source && (
            <p className="mt-2 text-xs text-slate-500">
              From{' '}
              <a href={program.description_source} target="_blank" rel="noopener noreferrer" className="link">
                {program.description_source.replace(/^https?:\/\//, '')}
              </a>
            </p>
          )}
        </Section>
      )}

      {program.specializations && program.specializations.length > 0 && (
        <Section title="Specializations">
          <ul className="flex flex-wrap gap-2">
            {program.specializations.map((s) => (
              <li key={s} className="tag">{s}</li>
            ))}
          </ul>
        </Section>
      )}

      {level === 'BS' &&
        (years.length ? (
          <Section title="Roadmap" action={<span className="text-slate-500">{totalCourses} courses over {keys.length} semesters</span>}>
            <div className="space-y-6">
              {years.map((yearKeys, i) => (
                <div key={i}>
                  <h3 className="eyebrow mb-2">Year {i + 1}</h3>
                  <div className="grid md:grid-cols-2 gap-4">
                    {yearKeys.map((k) => (
                      <SemesterTable key={k} title={parseSemester(k).label} courses={semesters[k]} />
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </Section>
        ) : (
          <Section title="Roadmap">
            <p className="text-slate-500">No semester roadmap is published for this program yet.</p>
          </Section>
        ))}

      {level !== 'BS' && (
        <Section title={`Graduate courses offered by ${name(unitId) || 'this department'}`}>
          {gradCourses.length === 0 ? (
            <p className="text-slate-500">The department’s graduate course list isn’t published on giki.edu.pk.</p>
          ) : (
            <ul className="list">
              {gradCourses.map((c) => (
                <li key={c.code}>
                  <Link to={`/courses/${encodeURIComponent(c.code)}`} className="list-row flex items-baseline gap-4">
                    <span className="code w-20 shrink-0">{c.code}</span>
                    <span className="flex-1 text-slate-900">{c.name || c.title}</span>
                    <span className="text-sm text-slate-500">{c.credit_hours != null ? `${c.credit_hours} cr` : ''}</span>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </Section>
      )}
    </div>
  );
};

export default ProgramDetailPage;
