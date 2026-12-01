import React, { useEffect, useMemo, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ExternalLink } from 'lucide-react';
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
            { label: 'Email', value: person.email ? <a href={`mailto:${person.email}`} className="link">{person.email}</a> : null },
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
              {shownPubs.map((p) => (
                <li key={p.id} className="px-4 py-3 text-sm text-slate-700 leading-relaxed flex gap-4">
                  <span className="w-10 shrink-0 text-slate-500">{p.year || '—'}</span>
                  <span className="flex-1">
                    {p.citation.replace(/^\s*\d+[.)]\s*/, '')}
                    {p.doi && (
                      <a href={`https://doi.org/${p.doi}`} target="_blank" rel="noopener noreferrer" className="link ml-1">
                        DOI
                      </a>
                    )}
                  </span>
                </li>
              ))}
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
