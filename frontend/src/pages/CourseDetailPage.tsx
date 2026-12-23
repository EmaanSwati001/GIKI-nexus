import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ExternalLink } from 'lucide-react';
import { getCourseDetail, getCourseRelated } from '../services/api';
import { useSaved } from '../context/SavedContext';
import { useUnits } from '../hooks/useUnits';
import { PageHeader, Section, Facts } from '../components/ui/Page';
import SaveButton from '../components/ui/SaveButton';
import LoadingSpinner from '../components/ui/LoadingSpinner';
import ErrorMessage from '../components/ui/ErrorMessage';
import type { Course } from '../types';

interface CourseRef {
  code: string;
  name?: string;
  credits?: string;
  status?: string;
}

const CourseList: React.FC<{ courses: CourseRef[] }> = ({ courses }) => (
  <ul className="list">
    {courses.map((c) => (
      <li key={c.code}>
        <Link to={`/courses/${encodeURIComponent(c.code)}`} className="list-row flex items-baseline gap-4">
          <span className="code w-20 shrink-0">{c.code}</span>
          <span className="flex-1 text-slate-900">{c.name || c.code}</span>
          {c.credits && <span className="text-sm text-slate-500">{c.credits}</span>}
        </Link>
      </li>
    ))}
  </ul>
);

function sourceLabel(url?: string) {
  if (!url) return null;
  if (url.includes('Prospectus')) return '2025 Undergraduate Prospectus';
  return url.replace(/^https?:\/\//, '').replace(/\/$/, '');
}

export const CourseDetailPage: React.FC = () => {
  const { '*': rawCourseCode } = useParams();
  const courseCode = rawCourseCode ? rawCourseCode.replace(/\/+$/, '') : undefined;
  const { addRecentlyViewed } = useSaved();
  const { short, name } = useUnits();
  const [course, setCourse] = useState<Course | null>(null);
  const [related, setRelated] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!courseCode) {
      setLoading(false);
      setError('Course not found.');
      return;
    }
    setLoading(true);
    setError(null);
    Promise.all([getCourseDetail(courseCode), getCourseRelated(courseCode).catch(() => null)])
      .then(([c, r]) => {
        setCourse(c);
        setRelated(r);
        addRecentlyViewed({ id: c.code, type: 'course', title: c.code, subtitle: c.name || c.title, link: `/courses/${encodeURIComponent(c.code)}` });
      })
      .catch((e) => setError(e.message || 'Course not found.'))
      .finally(() => setLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [courseCode]);

  if (loading) return <LoadingSpinner message="Loading course…" />;
  if (error || !course)
    return (
      <div>
        <PageHeader title="Course not found" back={{ to: '/courses', label: 'Courses' }} />
        <ErrorMessage message={error || 'This course is not in the catalog.'} />
      </div>
    );

  const title = course.name || course.title;
  const prereqInfo = related?.prerequisites;
  const direct: CourseRef[] = prereqInfo?.direct_prerequisites || [];
  const chain: string[] = prereqInfo?.prerequisite_chain || [];
  const unresolved: string[] = course.unresolved_prerequisites || [];
  const dependents: CourseRef[] = related?.dependent_courses || [];
  const programs: any[] = related?.programs || [];
  const resources: any[] = related?.coursehub_resources || [];
  const instructors: any[] = related?.coursehub_instructors?.all_instructors || [];
  const relatedFaculty: any[] = related?.related_faculty || [];
  const sources = [course.description_source, course.credits_source]
    .map(sourceLabel)
    .filter((s, i, a): s is string => !!s && a.indexOf(s) === i);

  return (
    <div className="max-w-4xl">
      <PageHeader
        back={{ to: '/courses', label: 'Courses' }}
        eyebrow={<span className="font-mono normal-case tracking-normal text-sm text-slate-600">{course.code}</span>}
        title={title}
        actions={
          <>
            <SaveButton item={{ id: course.code, type: 'course', title: `${course.code}: ${title}`, subtitle: short(course.unit), link: `/courses/${encodeURIComponent(course.code)}` }} />
            <Link to={`/graph?entity=course&id=${encodeURIComponent(course.code)}`} className="btn-secondary">
              Graph
            </Link>
          </>
        }
      >
        <Facts
          className="mt-6"
          items={[
            { label: 'Credits', value: course.credits ? `${course.credits} (lecture-lab-credit)` : course.credit_hours != null ? `${course.credit_hours} credit hours` : 'Not listed' },
            {
              label: 'Department',
              value: course.unit ? (
                <Link to={`/units?unit=${course.unit}`} className="link" title={name(course.unit)}>
                  {short(course.unit)}
                </Link>
              ) : null,
            },
            { label: 'Level', value: course.level === 'graduate' ? 'Graduate' : 'Undergraduate' },
            { label: 'Type', value: course.is_lab ? 'Lab' : 'Lecture' },
          ]}
        />
      </PageHeader>

      <Section title="About this course">
        {course.description ? (
          <p className="text-slate-700 leading-relaxed max-w-3xl">{course.description}</p>
        ) : (
          <p className="text-slate-500">No course description is published in the prospectus or on giki.edu.pk.</p>
        )}
      </Section>

      {instructors.length > 0 && (
        <Section title="Instructors" action={<span className="text-xs text-slate-500">via CourseHub</span>}>
          <div className="grid sm:grid-cols-2 gap-3">
            {(() => {
              // Ensure strict 1-card-per-instructor deduplication with combined programs
              const grouped = new Map<string, any>();
              for (const inst of instructors) {
                const key = inst.faculty_id
                  ? `id:${inst.faculty_id}`
                  : `name:${(inst.faculty_name || inst.name || '').trim().toLowerCase()}`;
                const progList: string[] = Array.isArray(inst.programs)
                  ? inst.programs
                  : inst.program_name
                  ? [inst.program_name]
                  : [];
                const prev = grouped.get(key);
                if (prev) {
                  for (const p of progList) {
                    if (p && !prev.programs.includes(p)) prev.programs.push(p);
                  }
                  if (!prev.designation && inst.designation) prev.designation = inst.designation;
                } else {
                  grouped.set(key, {
                    ...inst,
                    displayName: inst.faculty_name || inst.name,
                    programs: [...progList],
                  });
                }
              }
              return Array.from(grouped.values()).map((inst) => {
                const initials = (inst.displayName || '?')
                  .replace(/^(Prof\.|Dr\.|Engr\.|Mr\.|Ms\.|Mrs\.)\s*/gi, '')
                  .split(/\s+/)
                  .filter(Boolean)
                  .map((w: string) => w[0])
                  .slice(0, 2)
                  .join('')
                  .toUpperCase();
                return (
                  <div
                    key={inst.faculty_id || inst.displayName}
                    className="card p-4 border-t-4 border-t-accent-600 flex items-start gap-3"
                  >
                    <span className="w-10 h-10 rounded-full bg-accent-50 text-accent-800 border border-accent-100 grid place-items-center text-xs font-bold shrink-0">
                      {initials}
                    </span>
                    <div className="min-w-0 flex-1">
                      {inst.faculty_id ? (
                        <Link
                          to={`/faculty/${encodeURIComponent(inst.faculty_id)}`}
                          className="font-semibold text-navy-900 hover:text-accent-700 hover:underline block truncate"
                        >
                          {inst.displayName}
                        </Link>
                      ) : (
                        <span className="font-semibold text-navy-900 block truncate">
                          {inst.displayName}
                        </span>
                      )}
                      <p className="text-xs text-slate-500 mt-0.5">
                        {inst.designation || 'Course Instructor'}
                      </p>
                      {inst.programs.length > 0 && (
                        <div className="flex flex-wrap gap-1 mt-2">
                          {inst.programs.slice(0, 3).map((p: string) => (
                            <span
                              key={p}
                              className="badge bg-slate-100 text-slate-600 text-[11px] truncate max-w-[14rem]"
                              title={p}
                            >
                              {p}
                            </span>
                          ))}
                          {inst.programs.length > 3 && (
                            <span className="badge bg-slate-100 text-slate-600 text-[11px]">
                              +{inst.programs.length - 3} more
                            </span>
                          )}
                        </div>
                      )}
                    </div>
                  </div>
                );
              });
            })()}
          </div>
        </Section>
      )}

      {relatedFaculty.length > 0 && (
        <Section
          title={instructors.length > 0 ? 'Related Faculty' : 'Faculty & Subject Experts'}
          action={<span className="text-xs text-slate-500">by research area</span>}
        >
          <div className="grid sm:grid-cols-2 gap-3">
            {relatedFaculty.map((f) => {
              const initials = (f.name || '?')
                .replace(/^(Prof\.|Dr\.|Engr\.|Mr\.|Ms\.|Mrs\.)\s*/gi, '')
                .split(/\s+/)
                .filter(Boolean)
                .map((w: string) => w[0])
                .slice(0, 2)
                .join('')
                .toUpperCase();
              return (
                <Link
                  key={f.id}
                  to={`/faculty/${encodeURIComponent(f.id)}`}
                  className="card-hover p-4 border-t-4 border-t-gold-400 flex items-start gap-3 group"
                >
                  <span className="w-10 h-10 rounded-full bg-gold-50 text-gold-800 border border-gold-200 grid place-items-center text-xs font-bold shrink-0">
                    {initials}
                  </span>
                  <div className="min-w-0 flex-1">
                    <span className="font-semibold text-navy-900 group-hover:text-accent-700 block truncate">
                      {f.name}
                    </span>
                    <p className="text-xs text-slate-500 mt-0.5">
                      {f.designation || 'Faculty Member'}
                    </p>
                    <div className="flex flex-wrap gap-1 mt-2">
                      {(f.units || []).map((u: string) => (
                        <span key={u} className="badge bg-accent-50 text-accent-800 border border-accent-100 text-[11px]">
                          {short(u)}
                        </span>
                      ))}
                    </div>
                  </div>
                </Link>
              );
            })}
          </div>
        </Section>
      )}

      <Section title="Prerequisites">
        {direct.length === 0 && unresolved.length === 0 ? (
          <p className="text-slate-500">None listed.</p>
        ) : (
          <>
            {direct.length > 0 && <CourseList courses={direct} />}
            {chain.length > direct.length && (
              <p className="mt-3 text-sm text-slate-600">
                Full chain:{' '}
                {chain.map((code, i) => (
                  <React.Fragment key={code}>
                    {i > 0 && ' → '}
                    <Link to={`/courses/${encodeURIComponent(code)}`} className="link font-mono text-[0.8125rem]">
                      {code}
                    </Link>
                  </React.Fragment>
                ))}
              </p>
            )}
            {unresolved.length > 0 && (
              <p className="mt-3 text-sm text-amber-800">
                Also lists {unresolved.join(', ')}, which {unresolved.length === 1 ? 'is' : 'are'} not in the current catalog.
              </p>
            )}
          </>
        )}
      </Section>

      {dependents.length > 0 && (
        <Section title={`Required for (${dependents.length})`}>
          <CourseList courses={dependents} />
        </Section>
      )}

      {programs.length > 0 && (
        <Section title="Part of these programs">
          <ul className="list">
            {programs.map((p) => (
              <li key={p.id}>
                <Link to={`/programs/${encodeURIComponent(p.id)}`} className="list-row flex items-baseline justify-between gap-4">
                  <span className="text-slate-900">{p.name}</span>
                  {p.year && <span className="text-sm text-slate-500">Year {p.year}, semester {p.semester}</span>}
                </Link>
              </li>
            ))}
          </ul>
        </Section>
      )}

      {resources.length > 0 && (
        <Section title="Notes and past papers" action={<span className="text-slate-500">on CourseHub</span>}>
          <ul className="list">
            {resources.slice(0, 8).map((r) => (
              <li key={r.id}>
                <a href={r.coursehub_url} target="_blank" rel="noopener noreferrer" className="list-row flex items-baseline justify-between gap-4">
                  <span className="text-slate-900">
                    {r.code}
                    {r.alt_code ? ` (also ${r.alt_code})` : ''} · {r.program_name}
                  </span>
                  <ExternalLink className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                </a>
              </li>
            ))}
          </ul>
        </Section>
      )}

      {sources.length > 0 && <p className="mt-10 text-xs text-slate-500">Source: {sources.join('; ')}</p>}
    </div>
  );
};

export default CourseDetailPage;
