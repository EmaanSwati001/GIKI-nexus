import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ArrowRight, Search } from 'lucide-react';
import { getHealthStatus, getProjects, HealthStatus } from '../services/api';
import { useSaved } from '../context/SavedContext';
import { Section } from '../components/ui/Page';
import type { Project } from '../types';

const EXAMPLES = [
  'What are the prerequisites for CS222?',
  'Who researches computational fluid dynamics?',
  'Which graduate programs does FCSE offer?',
];

export const HomePage: React.FC = () => {
  const navigate = useNavigate();
  const { recentlyViewed } = useSaved();
  const [query, setQuery] = useState('');
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [projects, setProjects] = useState<Project[]>([]);

  useEffect(() => {
    getHealthStatus().then(setHealth).catch(() => setHealth(null));
    getProjects({ status: 'OPEN', limit: 4 })
      .then((r) => setProjects(r.items))
      .catch(() => setProjects([]));
  }, []);

  const counts = health?.entity_counts;
  const browse = [
    { label: 'Courses', to: '/courses', count: counts?.courses, note: 'Undergraduate and graduate' },
    { label: 'Programs', to: '/programs', count: counts?.programs, note: 'BS, MS and PhD' },
    { label: 'Faculty', to: '/faculty', count: counts?.faculty, note: 'With research interests' },
    { label: 'Research topics', to: '/research', count: counts?.research_areas, note: 'And who works on them' },
    { label: 'Departments', to: '/units', count: counts?.units, note: 'Faculties and departments' },
  ];

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    if (query.trim()) navigate(`/search?q=${encodeURIComponent(query.trim())}`);
  };

  return (
    <div>
      <section className="pt-4 pb-10 sm:pt-10 sm:pb-14 max-w-3xl">
        <h1 className="font-display text-4xl sm:text-5xl font-semibold tracking-tight text-slate-900 leading-[1.1]">
          Courses, people and research at GIKI, in one place.
        </h1>
        <p className="mt-4 text-lg text-slate-600">
          Look up any course and its prerequisites, find faculty working on a topic, or find teammates for a project.
        </p>
        <form onSubmit={submit} className="mt-8 flex gap-2" role="search">
          <div className="relative flex-1">
            <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Try “CS222”, “robotics” or a professor’s name"
              aria-label="Search GIKI Nexus"
              className="input-field pl-11 py-3 text-base"
            />
          </div>
          <button type="submit" className="btn-primary px-5">
            Search
          </button>
        </form>
      </section>

      <Section title="Browse">
        <ul className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
          {browse.map((b) => (
            <li key={b.to}>
              <Link to={b.to} className="card-hover block p-4 h-full">
                <span className="block font-display text-2xl font-semibold text-slate-900">
                  {b.count !== undefined ? b.count.toLocaleString() : '—'}
                </span>
                <span className="block mt-1 font-medium text-slate-900">{b.label}</span>
                <span className="block text-sm text-slate-500">{b.note}</span>
              </Link>
            </li>
          ))}
        </ul>
      </Section>

      <div className="grid lg:grid-cols-2 gap-x-10">
        <Section
          title="Projects looking for teammates"
          action={
            <Link to="/projects" className="link">
              All projects
            </Link>
          }
        >
          {projects.length === 0 ? (
            <p className="text-sm text-slate-500">
              No open projects right now.{' '}
              <Link to="/projects/new" className="link">
                Post one
              </Link>
              .
            </p>
          ) : (
            <ul className="list">
              {projects.map((p) => (
                <li key={p.id}>
                  <Link to={`/projects/${p.id}`} className="list-row block">
                    <span className="flex items-baseline justify-between gap-3">
                      <span className="font-medium text-slate-900 truncate">{p.title}</span>
                      <span className="text-sm text-slate-500 shrink-0">
                        {p.additional_members_needed} {p.additional_members_needed === 1 ? 'spot' : 'spots'}
                      </span>
                    </span>
                    {p.required_skills?.length > 0 && (
                      <span className="block text-sm text-slate-500 truncate">{p.required_skills.join(' · ')}</span>
                    )}
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </Section>

        <Section
          title="Ask the assistant"
          action={
            <Link to="/assistant" className="link">
              Open
            </Link>
          }
        >
          <p className="text-sm text-slate-600 mb-3">
            Answers come from the catalog and faculty data, and it says when something isn’t in the data.
          </p>
          <ul className="list">
            {EXAMPLES.map((q) => (
              <li key={q}>
                <Link to={`/assistant?q=${encodeURIComponent(q)}`} className="list-row flex items-center justify-between gap-3 text-slate-800">
                  <span>{q}</span>
                  <ArrowRight className="w-4 h-4 text-slate-400 shrink-0" />
                </Link>
              </li>
            ))}
          </ul>
        </Section>
      </div>

      {recentlyViewed.length > 0 && (
        <Section title="Recently viewed">
          <ul className="flex flex-wrap gap-2">
            {recentlyViewed.slice(0, 8).map((r) => (
              <li key={r.id}>
                <Link to={r.link} className="btn-secondary py-1.5 text-sm">
                  {r.title}
                </Link>
              </li>
            ))}
          </ul>
        </Section>
      )}
    </div>
  );
};

export default HomePage;
