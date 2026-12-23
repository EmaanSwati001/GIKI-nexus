import React, { useEffect, useMemo, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ExternalLink, Mail } from 'lucide-react';
import { getFacultyDetail, getFacultyPublications, getFacultyResearchAreas } from '../services/api';
import { useSaved } from '../context/SavedContext';
import { useUnits } from '../hooks/useUnits';
import { PageHeader, Section, Facts } from '../components/ui/Page';
import SaveButton from '../components/ui/SaveButton';
import LoadingSpinner from '../components/ui/LoadingSpinner';
import ErrorMessage from '../components/ui/ErrorMessage';
import { Avatar } from './FacultyPage';
import type { Faculty, Publication, ResearchArea } from '../types';

const PUBS_INITIAL = 10;

function cleanEmail(raw?: string | null): string | null {
  if (!raw) return null;
  const cleaned = raw.replace(/^email:\s*/i, '').replace(/[;,]+$/, '').trim();
  const match = cleaned.match(/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/);
  return match ? match[0] : cleaned || null;
}

function parseCitation(raw: string): { title: string; authors: string; venue: string } {
  const text = (raw || '').replace(/^\s*\d+[.)]\s*/, '').trim();
  // Match quoted paper title: “Title” or "Title"
  const quoted = text.match(/^([^“"]*)[“"]([^”"]+)[”"][.,\s]*(.*)$/);
  if (quoted && quoted[2].trim().length >= 8) {
    return {
      authors: quoted[1].replace(/[.,;\s]+$/, '').trim(),
      title: quoted[2].replace(/[.,;\s]+$/, '').trim(),
      venue: quoted[3].replace(/^[.,;\s]+/, '').trim(),
    };
  }
  // Fallback: split on sentence boundary where typical citation separates authors / title / venue
  const parts = text.split(/\.\s+/);
  if (parts.length >= 3 && parts[1].length >= 12) {
    return {
      authors: parts[0].trim(),
      title: parts[1].trim(),
      venue: parts.slice(2).join('. ').trim(),
    };
  }
  return { title: text, authors: '', venue: '' };
}

export const FacultyDetailPage: React.FC = () => {
  const { facultyId } = useParams<{ facultyId: string }>();
  const { addRecentlyViewed } = useSaved();
  const { short, name } = useUnits();
  const [person, setPerson] = useState<Faculty | null>(null);
  const [areas, setAreas] = useState<ResearchArea[]>([]);
  const [pubs, setPubs] = useState<Publication[]>([]);
  const [showAllPubs, setShowAllPubs] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!facultyId) return;
    setLoading(true);
    setError(null);
    setShowAllPubs(false);
    Promise.all([
      getFacultyDetail(facultyId),
      getFacultyResearchAreas(facultyId).catch(() => []),
      getFacultyPublications(facultyId).catch(() => []),
    ])
      .then(([f, a, p]) => {
        setPerson(f);
        setAreas(a);
        setPubs(p);
        addRecentlyViewed({ id: f.id, type: 'faculty', title: f.name, subtitle: f.designation, link: `/faculty/${f.id}` });
      })
      .catch((e) => setError(e.message || 'Profile not found.'))
      .finally(() => setLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [facultyId]);

  const sortedPubs = useMemo(() => [...pubs].sort((a, b) => (b.year || 0) - (a.year || 0)), [pubs]);

  if (loading) return <LoadingSpinner message="Loading profile…" />;
  if (error || !person)
    return (
      <div>
        <PageHeader title="Profile not found" back={{ to: '/faculty', label: 'Faculty' }} />
        <ErrorMessage message={error || 'This person is not in the faculty list.'} />
      </div>
    );

  const units = person.units || [];
  const email = cleanEmail(person.email);
  const shownPubs = showAllPubs ? sortedPubs : sortedPubs.slice(0, PUBS_INITIAL);
  const statusNote =
    person.status === 'on_leave' ? 'On leave' : person.status === 'on_study_leave' ? 'On study leave' : null;

  return (
    <div className="max-w-4xl">
      <PageHeader
        back={{ to: '/faculty', label: 'Faculty' }}
        title={
          <span className="flex items-center gap-4">
            <Avatar name={person.name} src={person.photo_url} size={64} />
            <span>{person.name}</span>
          </span>
        }
        description={[person.designation, statusNote].filter(Boolean).join(' · ')}
        actions={
          <>
            {email && (
              <a href={`mailto:${email}`} className="btn-primary" title={`Email ${person.name}`}>
                <Mail className="w-3.5 h-3.5" /> Email
              </a>
            )}
            <SaveButton item={{ id: person.id, type: 'faculty', title: person.name, subtitle: person.designation, link: `/faculty/${person.id}` }} />
            {person.profile_url && (
              <a href={person.profile_url} target="_blank" rel="noopener noreferrer" className="btn-secondary">
                giki.edu.pk <ExternalLink className="w-3.5 h-3.5" />
              </a>
            )}
          </>
        }
      >
        <Facts
          className="mt-6"
          items={[
            {
              label: units.length > 1 ? 'Departments' : 'Department',
              value: units.length
                ? units.map((u, i) => (
                    <React.Fragment key={u}>
                      {i > 0 && ', '}
                      <Link to={`/units?unit=${u}`} className="link" title={name(u)}>
                        {short(u)}
                      </Link>
                    </React.Fragment>
                  ))
                : null,
            },
            { label: 'GIKI Email', value: email ? <a href={`mailto:${email}`} className="link font-medium">{email}</a> : null },
            { label: 'Office', value: person.office },
            { label: 'Phone', value: person.phone_or_ext },
          ]}
        />
        {!person.verified && (
          <p className="mt-4 text-sm text-amber-800">
            This profile is incomplete on giki.edu.pk, so some details may be missing.
          </p>
        )}
      </PageHeader>

      {(areas.length > 0 || person.research_interests?.length > 0 || person.research_summary) && (
        <Section title="Research">
          {areas.length > 0 ? (
            <ul className="flex flex-wrap gap-2">
              {areas.map((a) => (
                <li key={a.id}>
                  <Link to={`/faculty?research_area=${encodeURIComponent(a.id)}`} className="tag hover:bg-slate-200" title="Others working on this">
                    {a.label || a.name}
                  </Link>
                </li>
              ))}
            </ul>
          ) : (
            person.research_interests?.length > 0 && <p className="text-slate-700">{person.research_interests.join(' · ')}</p>
          )}
          {person.research_summary && <p className="mt-3 text-slate-700 leading-relaxed">{person.research_summary}</p>}
        </Section>
      )}

      <Section title={`Courses Taught${person.courses_taught?.length ? ` (${person.courses_taught.length})` : ''}`}>
        {!person.courses_taught || person.courses_taught.length === 0 ? (
          <p className="text-slate-500">
            No courses are currently listed for this faculty member on CourseHub.
          </p>
        ) : (
          <ul className="list">
            {person.courses_taught.map((c) => {
              const isFileOnly =
                c.source_kinds?.length && !c.source_kinds.includes('course_instructor');
              const metaParts = [
                c.credits ? `${c.credits} cr` : null,
                c.programs?.length ? c.programs.slice(0, 3).join(', ') : null,
                isFileOnly ? 'via CourseHub materials' : null,
              ].filter(Boolean);
              return (
                <li
                  key={c.code}
                  className="px-4 py-3 text-sm text-slate-700 flex flex-wrap items-center justify-between gap-2"
                >
                  <div className="min-w-0">
                    {c.has_nexus_course ? (
                      <Link
                        to={`/courses/${encodeURIComponent(c.code)}`}
                        className="font-medium text-slate-900 hover:underline"
                      >
                        <span className="font-mono text-xs text-slate-500 mr-2">{c.code}</span>
                        {c.name}
                      </Link>
                    ) : (
                      <span className="font-medium text-slate-900">
                        <span className="font-mono text-xs text-slate-500 mr-2">{c.code}</span>
                        {c.name}
                      </span>
                    )}
                    {metaParts.length > 0 && (
                      <div className="text-xs text-slate-500 mt-0.5">{metaParts.join(' · ')}</div>
                    )}
                  </div>
                  {c.coursehub_url && (
                    <a
                      href={c.coursehub_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="link text-xs inline-flex items-center gap-1 shrink-0"
                    >
                      CourseHub <ExternalLink className="w-3 h-3" />
                    </a>
                  )}
                </li>
              );
            })}
          </ul>
        )}
      </Section>

      {person.qualifications?.length > 0 && (
        <Section title="Qualifications">
          <ul className="space-y-1.5 text-slate-700">
            {person.qualifications.map((q) => (
              <li key={q}>{q}</li>
            ))}
          </ul>
        </Section>
      )}

      <Section title={`Publications${pubs.length ? ` (${pubs.length})` : ''}`}>
        {pubs.length === 0 ? (
          <p className="text-slate-500">No publications are listed on this person’s giki.edu.pk profile.</p>
        ) : (
          <>
            <ol className="list">
              {shownPubs.map((p) => {
                const parsed = parseCitation(p.citation);
                const scholarQuery = encodeURIComponent(
                  p.title || parsed.title || p.citation.replace(/^\s*\d+[.)]\s*/, '')
                );
                const scholarUrl = `https://scholar.google.com/scholar?q=${scholarQuery}`;
                const doiUrl = p.doi ? `https://doi.org/${p.doi.replace(/^https?:\/\/doi\.org\//i, '')}` : null;
                return (
                  <li key={p.id} className="px-4 py-3.5 text-sm leading-relaxed flex gap-4">
                    <span className="w-11 shrink-0 font-mono text-xs text-slate-500 pt-0.5">
                      {p.year || '—'}
                    </span>
                    <div className="flex-1 min-w-0 space-y-1">
                      <p className="font-medium text-slate-900">
                        {doiUrl || scholarUrl ? (
                          <a
                            href={doiUrl || scholarUrl}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="hover:underline hover:text-accent-700"
                          >
                            {p.title || parsed.title}
                          </a>
                        ) : (
                          p.title || parsed.title
                        )}
                      </p>
                      {parsed.authors && (
                        <p className="text-xs text-slate-600">{parsed.authors}</p>
                      )}
                      {(p.venue || parsed.venue) && (
                        <p className="text-xs text-slate-500 italic">{p.venue || parsed.venue}</p>
                      )}
                      <div className="flex flex-wrap items-center gap-x-4 gap-y-1 pt-0.5 text-xs">
                        {doiUrl && (
                          <a
                            href={doiUrl}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="link inline-flex items-center gap-1 font-medium"
                          >
                            Open Paper (DOI) <ExternalLink className="w-3 h-3" />
                          </a>
                        )}
                        <a
                          href={scholarUrl}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="link inline-flex items-center gap-1"
                        >
                          Google Scholar <ExternalLink className="w-3 h-3" />
                        </a>
                      </div>
                    </div>
                  </li>
                );
              })}
            </ol>
            {sortedPubs.length > PUBS_INITIAL && (
              <button onClick={() => setShowAllPubs((v) => !v)} className="btn-secondary mt-4">
                {showAllPubs ? 'Show fewer' : `Show all ${sortedPubs.length}`}
              </button>
            )}
          </>
        )}
      </Section>
    </div>
  );
};

export default FacultyDetailPage;
