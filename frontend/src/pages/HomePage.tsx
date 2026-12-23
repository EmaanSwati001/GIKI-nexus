import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  ArrowRight,
  BookOpen,
  Building2,
  CheckCircle2,
  Compass,
  FolderGit2,
  GitBranch,
  GraduationCap,
  Layers,
  Library,
  LogIn,
  Plus,
  Search,
  Share2,
  ShieldCheck,
  Sparkles,
  UserPlus,
  Users,
} from 'lucide-react';
import { getHealthStatus, getProjects, getUnits, HealthStatus } from '../services/api';
import { useSaved } from '../context/SavedContext';
import { useAuth } from '../context/AuthContext';
import type { Project, Unit } from '../types';

const EXAMPLE_QUESTIONS = [
  'What are the prerequisites for CS222?',
  'Who researches computational fluid dynamics?',
  'Which graduate programs does FCSE offer?',
  'I want to study NLP — what courses exist at GIKI?',
];

const QUICK_SEARCHES = ['CS222', 'Robotics', 'Machine Learning', 'FCSE'];

const CORE_MODULES = [
  {
    title: 'Courses & Prerequisites',
    description:
      'Explore undergraduate and graduate courses with standardized lecture/lab credits, prerequisite chains, and CourseHub links.',
    to: '/courses',
    cta: 'Browse courses',
    icon: BookOpen,
    accent: 'bg-accent-50 text-accent-700 border-accent-200/80',
    tags: ['Credit hours', 'Prereq trees', 'Programs'],
  },
  {
    title: 'Faculty & Publications',
    description:
      'Discover faculty profiles, academic ranks, dual department appointments, normalized research topics, and curated citations.',
    to: '/faculty',
    cta: 'View faculty',
    icon: Users,
    accent: 'bg-teal-50 text-teal-700 border-teal-200/80',
    tags: ['Research areas', 'Citations', 'Profiles'],
  },
  {
    title: 'Academic Knowledge Graph',
    description:
      'Inspect an interactive network connecting courses, prerequisites, faculty, publications, programs, and academic units.',
    to: '/graph',
    cta: 'Open graph',
    icon: Share2,
    accent: 'bg-indigo-50 text-indigo-700 border-indigo-200/80',
    tags: ['Entity links', 'Multi-hop', 'Visual explorer'],
  },
  {
    title: 'Project Teammate Finder',
    description:
      'Create a student profile, post open projects, get explainable skill-based matches, and collaborate with consent-based contact sharing.',
    to: '/projects',
    cta: 'Find teammates',
    icon: FolderGit2,
    accent: 'bg-amber-50 text-amber-700 border-amber-200/80',
    tags: ['Skill matching', 'Applications', 'Notifications'],
  },
  {
    title: 'AI Academic Assistant',
    description:
      'Ask questions in plain English backed by the curated GIKI dataset—clearly separating verified facts from missing information.',
    to: '/assistant',
    cta: 'Ask assistant',
    icon: Sparkles,
    accent: 'bg-sky-50 text-sky-700 border-sky-200/80',
    tags: ['Dataset-grounded', 'Citations', 'Fact-checked'],
  },
  {
    title: 'Degree Programs & CourseHub',
    description:
      'Trace BS, MS, and PhD degree structures across faculties and browse cross-referenced CourseHub study resources.',
    to: '/programs',
    cta: 'Explore programs',
    icon: GraduationCap,
    accent: 'bg-slate-100 text-slate-700 border-slate-200',
    tags: ['BS / MS / PhD', 'Curricula', 'Resources'],
  },
];

const WORKFLOW_STEPS = [
  {
    step: '01',
    title: 'Search & Trace Academics',
    detail:
      'Look up any course code, prerequisite tree, degree program, or department across GIKI in seconds.',
  },
  {
    step: '02',
    title: 'Map Faculty & Research',
    detail:
      'Follow research areas through the Knowledge Graph or ask the AI Assistant to locate advisors and publications.',
  },
  {
    step: '03',
    title: 'Form Your Project Team',
    detail:
      'Publish a student profile with your skills, browse open campus projects, and connect with matching teammates.',
  },
];

const INTEGRITY_PRINCIPLES = [
  {
    title: 'Zero-Invention Policy',
    detail:
      'Missing emails, unassigned fields, or unresolved prerequisite codes are flagged transparently rather than fabricated.',
  },
  {
    title: 'Curated & Deduplicated Data',
    detail:
      'Automated validation pipelines standardize credits, reconcile faculty designations, and remove duplicate citations.',
  },
  {
    title: 'Privacy-Conscious Collaboration',
    detail:
      'Account-based authentication protects profiles across students, scholars, researchers, and instructors, with consent-based contact sharing.',
  },
];

export const HomePage: React.FC = () => {
  const navigate = useNavigate();
  const { recentlyViewed } = useSaved();
  const { user } = useAuth();
  const [query, setQuery] = useState('');
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [projects, setProjects] = useState<Project[]>([]);
  const [units, setUnits] = useState<Unit[]>([]);

  useEffect(() => {
    getHealthStatus().then(setHealth).catch(() => setHealth(null));
    getProjects({ status: 'OPEN', limit: 4 })
      .then((r) => setProjects(r.items))
      .catch(() => setProjects([]));
    getUnits()
      .then(setUnits)
      .catch(() => setUnits([]));
  }, []);

  const counts = health?.entity_counts;
  const graphStats = health?.graph;
  const graphNodes = graphStats?.total_nodes ?? graphStats?.node_count;
  const graphEdges = graphStats?.total_edges ?? graphStats?.edge_count;

  const snapshotMetrics = [
    { label: 'Courses', value: counts?.courses, to: '/courses', note: 'Catalog & prereqs' },
    { label: 'Faculty', value: counts?.faculty, to: '/faculty', note: 'Verified profiles' },
    { label: 'Research Areas', value: counts?.research_areas, to: '/research', note: 'Normalized topics' },
    { label: 'Publications', value: counts?.publications, to: '/faculty', note: 'Deduplicated' },
    { label: 'Programs', value: counts?.programs, to: '/programs', note: 'BS, MS & PhD' },
    { label: 'Academic Units', value: counts?.units, to: '/units', note: 'Faculties & depts' },
  ];

  const featuredUnits = units.filter((u) => !u.parent).slice(0, 6);

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    if (query.trim()) navigate(`/search?q=${encodeURIComponent(query.trim())}`);
  };

  return (
    <div className="space-y-14 sm:space-y-16">
      {/* HERO */}
      <section className="relative rounded-3xl bg-gradient-to-br from-navy-950 via-[#0f1f3d] to-[#112a46] text-white p-6 sm:p-10 lg:p-12 overflow-hidden shadow-xl border border-navy-800/80">
        {/* Ambient decorative glow */}
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -top-32 -left-24 w-96 h-96 rounded-full bg-accent-500/20 blur-3xl"
        />
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -bottom-32 right-0 w-96 h-96 rounded-full bg-teal-400/15 blur-3xl"
        />

        <div className="relative grid lg:grid-cols-12 gap-8 lg:gap-10 items-center">
          {/* Left: Narrative & Search */}
          <div className="lg:col-span-7">
            <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-white/10 backdrop-blur border border-white/15 text-xs font-medium text-accent-100 mb-6">
              <span
                className={`w-2 h-2 rounded-full ${
                  health?.status === 'healthy' ? 'bg-teal-400 animate-pulse' : 'bg-accent-300'
                }`}
              />
              <span>Ghulam Ishaq Khan Institute · Academic &amp; Research Hub</span>
            </div>

            <h1 className="font-display text-4xl sm:text-5xl lg:text-[3.25rem] font-semibold tracking-tight text-white leading-[1.08]">
              Courses, research, and project teammates at GIKI —{' '}
              <span className="bg-gradient-to-r from-gold-300 via-amber-200 to-gold-400 bg-clip-text text-transparent">
                unified.
              </span>
            </h1>

            <p className="mt-5 text-base sm:text-lg text-slate-300 leading-relaxed max-w-2xl">
              Explore GIKI’s entire course catalog, prerequisite chains, faculty publications, and
              interactive knowledge graph—paired with an FYP Teammate Finder and a grounded AI
              Academic Assistant.
            </p>

            {/* Unified Search */}
            <form onSubmit={submit} className="mt-7 flex flex-col sm:flex-row gap-2.5" role="search">
              <div className="relative flex-1">
                <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
                <input
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  placeholder="Try “AI331”, “robotics”, or a professor’s name"
                  aria-label="Search GIKI Nexus"
                  className="w-full rounded-xl bg-white text-slate-900 placeholder:text-slate-400 pl-11 pr-4 py-3 text-base shadow-lg border-0 focus:outline-none focus:ring-2 focus:ring-teal-400"
                />
              </div>
              <button
                type="submit"
                className="inline-flex items-center justify-center gap-2 rounded-xl bg-gold-500 hover:bg-gold-400 text-navy-950 font-semibold px-6 py-3 text-sm sm:text-base shrink-0 shadow-lg transition-colors"
              >
                Search
                <ArrowRight className="w-4 h-4" />
              </button>
            </form>

            {/* Quick search suggestions */}
            <div className="mt-3.5 flex flex-wrap items-center gap-2 text-xs text-slate-300">
              <span>Quick try:</span>
              {QUICK_SEARCHES.map((term) => (
                <Link
                  key={term}
                  to={`/search?q=${encodeURIComponent(term)}`}
                  className="px-2.5 py-1 rounded-full bg-white/10 border border-white/15 text-slate-100 hover:bg-white/20 transition-colors"
                >
                  {term}
                </Link>
              ))}
            </div>

            {/* Primary CTAs */}
            <div className="mt-7 flex flex-wrap gap-2.5">
              <Link
                to="/courses"
                className="inline-flex items-center gap-2 rounded-xl bg-white text-navy-950 hover:bg-slate-100 font-semibold px-4 py-2.5 text-sm shadow transition-colors"
              >
                <Compass className="w-4 h-4" />
                Explore Courses
              </Link>
              <Link
                to="/graph"
                className="inline-flex items-center gap-2 rounded-xl bg-white/10 hover:bg-white/20 text-white border border-white/20 font-medium px-4 py-2.5 text-sm transition-colors"
              >
                <Share2 className="w-4 h-4 text-teal-300" />
                Knowledge Graph
              </Link>
              <Link
                to="/projects"
                className="inline-flex items-center gap-2 rounded-xl bg-white/10 hover:bg-white/20 text-white border border-white/20 font-medium px-4 py-2.5 text-sm transition-colors"
              >
                <Users className="w-4 h-4" />
                Teammate Finder
              </Link>
              <Link
                to="/assistant"
                className="inline-flex items-center gap-2 rounded-xl bg-white/10 hover:bg-white/20 text-white border border-white/20 font-medium px-4 py-2.5 text-sm transition-colors"
              >
                <Sparkles className="w-4 h-4 text-amber-300" />
                AI Assistant
              </Link>
              {!user ? (
                <Link
                  to="/login"
                  className="inline-flex items-center gap-2 rounded-xl bg-white/10 hover:bg-white/20 text-white border border-white/20 font-medium px-4 py-2.5 text-sm transition-colors"
                >
                  <LogIn className="w-4 h-4" />
                  Login
                </Link>
              ) : (
                <Link
                  to="/my-space"
                  className="inline-flex items-center gap-2 rounded-xl bg-teal-500/20 hover:bg-teal-500/30 text-teal-200 border border-teal-400/40 font-medium px-4 py-2.5 text-sm transition-colors"
                >
                  <CheckCircle2 className="w-4 h-4" />
                  {user.name}
                </Link>
              )}
            </div>
          </div>

          {/* Right: Institutional Index Snapshot Card */}
          <div className="lg:col-span-5">
            <div className="rounded-2xl bg-white/5 backdrop-blur-md text-white border border-white/15 p-6 sm:p-7 relative overflow-hidden shadow-2xl">
              <div className="relative">
                <div className="flex items-center justify-between gap-2 pb-4 border-b border-white/10">
                  <div>
                    <p className="text-[11px] font-mono uppercase tracking-widest text-teal-300">
                      Nexus Live Index
                    </p>
                    <h2 className="font-display text-lg font-semibold text-white mt-0.5">
                      Curated GIKI Dataset
                    </h2>
                  </div>
                  <Link
                    to="/graph"
                    className="inline-flex items-center gap-1 text-xs font-medium text-teal-300 hover:text-teal-200"
                  >
                    <Share2 className="w-3.5 h-3.5" />
                    Open Graph
                  </Link>
                </div>

                <div className="grid grid-cols-2 gap-3 mt-5">
                  {snapshotMetrics.map((m) => (
                    <Link
                      key={m.label}
                      to={m.to}
                      className="group rounded-xl bg-white/5 hover:bg-white/10 border border-white/10 hover:border-teal-400/50 p-3.5 transition-all"
                    >
                      <span className="block font-display text-2xl font-semibold text-white tracking-tight">
                        {m.value !== undefined ? m.value.toLocaleString() : '—'}
                      </span>
                      <span className="block text-sm font-medium text-slate-200 group-hover:text-white mt-0.5">
                        {m.label}
                      </span>
                      <span className="block text-[11px] text-slate-400 mt-0.5">{m.note}</span>
                    </Link>
                  ))}
                </div>

                <div className="mt-5 pt-4 border-t border-white/10 flex items-center justify-between gap-3 text-xs">
                  <div className="text-slate-300 flex items-center gap-2">
                    <GitBranch className="w-4 h-4 text-teal-400 shrink-0" />
                    <span>
                      {graphNodes
                        ? `${graphNodes.toLocaleString()} nodes · ${(
                            graphEdges ?? 0
                          ).toLocaleString()} relationships`
                        : 'Directed academic relationship graph'}
                    </span>
                  </div>
                  <Link
                    to="/graph"
                    className="text-teal-300 hover:text-white font-medium inline-flex items-center gap-1 shrink-0"
                  >
                    Inspect <ArrowRight className="w-3.5 h-3.5" />
                  </Link>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* CORE CAPABILITIES */}
      <section aria-labelledby="capabilities-heading">
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3 mb-6">
          <div>
            <p className="eyebrow">Platform Capabilities</p>
            <h2 id="capabilities-heading" className="font-display text-2xl sm:text-3xl font-semibold text-slate-900 mt-1">
              Everything inside GIKI Nexus
            </h2>
          </div>
          <p className="text-sm text-slate-600 max-w-md">
            Designed around verified prospectus data, faculty research profiles, and student project collaboration.
          </p>
        </div>

        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
          {CORE_MODULES.map((item) => {
            const Icon = item.icon;
            return (
              <Link
                key={item.title}
                to={item.to}
                className="group card p-5 sm:p-6 flex flex-col justify-between hover:border-slate-300 hover:shadow-card transition-all"
              >
                <div>
                  <div className="flex items-center justify-between gap-3 mb-4">
                    <span
                      className={`w-10 h-10 rounded-lg border grid place-items-center ${item.accent}`}
                    >
                      <Icon className="w-5 h-5" />
                    </span>
                    <ArrowRight className="w-4 h-4 text-slate-400 group-hover:text-accent-700 group-hover:translate-x-0.5 transition-all" />
                  </div>

                  <h3 className="font-display text-lg font-semibold text-slate-900 group-hover:text-accent-800 transition-colors">
                    {item.title}
                  </h3>
                  <p className="mt-2 text-sm text-slate-600 leading-relaxed">{item.description}</p>
                </div>

                <div className="mt-5 pt-4 border-t border-slate-100 flex items-center justify-between gap-2">
                  <div className="flex flex-wrap gap-1.5">
                    {item.tags.map((tag) => (
                      <span key={tag} className="tag text-[11px]">
                        {tag}
                      </span>
                    ))}
                  </div>
                  <span className="text-xs font-medium text-accent-700 shrink-0">{item.cta}</span>
                </div>
              </Link>
            );
          })}
        </div>
      </section>

      {/* ACADEMIC UNITS / FACULTIES */}
      {featuredUnits.length > 0 && (
        <section aria-labelledby="units-heading">
          <div className="flex items-baseline justify-between gap-4 mb-5">
            <div>
              <p className="eyebrow">Faculties &amp; Departments</p>
              <h2 id="units-heading" className="font-display text-2xl font-semibold text-slate-900 mt-1">
                Browse by academic unit
              </h2>
            </div>
            <Link to="/units" className="link text-sm font-medium inline-flex items-center gap-1">
              All departments <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>

          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3.5">
            {featuredUnits.map((u) => (
              <div key={u.id} className="card p-4 sm:p-5 flex flex-col justify-between">
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <span className="inline-flex items-center gap-1.5 font-mono text-xs font-medium px-2 py-0.5 rounded bg-navy-50 text-navy-800 border border-navy-100">
                      <Building2 className="w-3.5 h-3.5" />
                      {u.short || u.id.toUpperCase()}
                    </span>
                    {u.faculty_count ? (
                      <span className="text-xs text-slate-500">{u.faculty_count} faculty</span>
                    ) : null}
                  </div>
                  <h3 className="mt-2.5 font-medium text-slate-900 leading-snug">{u.name}</h3>
                  {u.description && (
                    <p className="mt-1.5 text-xs text-slate-600 line-clamp-2">{u.description}</p>
                  )}
                </div>

                <div className="mt-4 pt-3 border-t border-slate-100 flex items-center gap-4 text-xs font-medium">
                  <Link to={`/courses?unit=${encodeURIComponent(u.id)}`} className="link">
                    Courses
                  </Link>
                  <Link to={`/faculty?unit=${encodeURIComponent(u.id)}`} className="link">
                    Faculty
                  </Link>
                  <Link to={`/units?unit=${encodeURIComponent(u.id)}`} className="text-slate-500 hover:text-slate-800 ml-auto">
                    Overview
                  </Link>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* LIVE WORKSPACE: TEAMMATE FINDER + AI ASSISTANT */}
      <section className="grid lg:grid-cols-2 gap-8" aria-label="Live discovery tools">
        {/* Teammate Finder */}
        <div className="card p-6 flex flex-col justify-between">
          <div>
            <div className="flex items-start justify-between gap-4 mb-4">
              <div>
                <p className="eyebrow">Teammate Finder</p>
                <h2 className="font-display text-xl font-semibold text-slate-900 mt-1">
                  Projects looking for teammates
                </h2>
              </div>
              <Link to="/projects" className="link text-sm shrink-0">
                All projects
              </Link>
            </div>

            <p className="text-sm text-slate-600 mb-4">
              Find capstone, hackathon, or research collaborators matched by complementary skills and
              shared domains.
            </p>

            {projects.length === 0 ? (
              <div className="rounded-lg border border-dashed border-slate-300 bg-surface-50 p-5 text-sm text-slate-600">
                No open recruiting projects right now. Be the first to{' '}
                <Link to="/projects/new" className="link font-medium">
                  post a project
                </Link>{' '}
                or{' '}
                <Link to="/profiles/new" className="link font-medium">
                  create your student profile
                </Link>
                .
              </div>
            ) : (
              <ul className="list">
                {projects.map((p) => (
                  <li key={p.id}>
                    <Link to={`/projects/${p.id}`} className="list-row block py-3.5">
                      <span className="flex items-baseline justify-between gap-3">
                        <span className="font-medium text-slate-900 truncate">{p.title}</span>
                        <span className="badge bg-teal-50 text-teal-800 border border-teal-200 shrink-0">
                          {p.additional_members_needed}{' '}
                          {p.additional_members_needed === 1 ? 'spot' : 'spots'}
                        </span>
                      </span>
                      {p.required_skills?.length > 0 && (
                        <span className="block mt-1 text-xs text-slate-500 truncate">
                          Needs: {p.required_skills.join(' · ')}
                        </span>
                      )}
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="mt-5 pt-4 border-t border-slate-100 flex flex-wrap gap-2.5">
            <Link to="/profiles/new" className="btn-secondary text-xs py-2">
              <UserPlus className="w-3.5 h-3.5" />
              Create Student Profile
            </Link>
            <Link to="/projects/new" className="btn-primary text-xs py-2">
              <Plus className="w-3.5 h-3.5" />
              Post a Project
            </Link>
          </div>
        </div>

        {/* AI Academic Assistant */}
        <div className="card p-6 flex flex-col justify-between">
          <div>
            <div className="flex items-start justify-between gap-4 mb-4">
              <div>
                <p className="eyebrow">AI Academic Assistant</p>
                <h2 className="font-display text-xl font-semibold text-slate-900 mt-1">
                  Ask grounded questions
                </h2>
              </div>
              <Link to="/assistant" className="link text-sm shrink-0">
                Open chat
              </Link>
            </div>

            <p className="text-sm text-slate-600 mb-4">
              Answers are retrieved from GIKI’s verified catalog, faculty, and research records—with
              direct entity citations and clear notices whenever data is missing.
            </p>

            <ul className="list">
              {EXAMPLE_QUESTIONS.map((q) => (
                <li key={q}>
                  <Link
                    to={`/assistant?q=${encodeURIComponent(q)}`}
                    className="list-row flex items-center justify-between gap-3 text-sm text-slate-800 py-3.5"
                  >
                    <span>{q}</span>
                    <ArrowRight className="w-4 h-4 text-slate-400 shrink-0" />
                  </Link>
                </li>
              ))}
            </ul>
          </div>

          <div className="mt-5 pt-4 border-t border-slate-100 flex items-center justify-between text-xs text-slate-500">
            <span className="inline-flex items-center gap-1.5">
              <CheckCircle2 className="w-3.5 h-3.5 text-teal-600" />
              Works offline or with Gemini / Groq LLM routing
            </span>
            <Link to="/assistant" className="link font-medium">
              Start asking →
            </Link>
          </div>
        </div>
      </section>

      {/* HOW IT WORKS & DATA INTEGRITY */}
      <section className="grid lg:grid-cols-12 gap-6 items-stretch" aria-label="Architecture and principles">
        <div className="lg:col-span-7 card p-6 sm:p-7">
          <div className="flex items-center gap-2 text-accent-700 mb-2">
            <Layers className="w-4 h-4" />
            <span className="eyebrow text-accent-700">How It Works</span>
          </div>
          <h2 className="font-display text-xl sm:text-2xl font-semibold text-slate-900">
            From course lookup to team formation
          </h2>

          <div className="mt-6 space-y-5">
            {WORKFLOW_STEPS.map((s) => (
              <div key={s.step} className="flex gap-4">
                <span className="font-mono text-xs font-semibold text-accent-700 bg-accent-50 border border-accent-200/80 rounded-md w-9 h-9 grid place-items-center shrink-0">
                  {s.step}
                </span>
                <div>
                  <h3 className="font-medium text-slate-900">{s.title}</h3>
                  <p className="mt-0.5 text-sm text-slate-600 leading-relaxed">{s.detail}</p>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="lg:col-span-5 rounded-xl bg-surface-50 border border-slate-200 p-6 sm:p-7 flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-2 text-teal-700 mb-2">
              <ShieldCheck className="w-4 h-4" />
              <span className="eyebrow text-teal-700">Engineering Principles</span>
            </div>
            <h2 className="font-display text-xl font-semibold text-slate-900">
              Built with data rigor
            </h2>

            <ul className="mt-5 space-y-4">
              {INTEGRITY_PRINCIPLES.map((p) => (
                <li key={p.title} className="border-l-2 border-teal-600/50 pl-3.5">
                  <h3 className="text-sm font-medium text-slate-900">{p.title}</h3>
                  <p className="mt-0.5 text-xs text-slate-600 leading-relaxed">{p.detail}</p>
                </li>
              ))}
            </ul>
          </div>

          <div className="mt-6 pt-4 border-t border-slate-200 flex items-center justify-between text-xs text-slate-500">
            <span className="inline-flex items-center gap-1.5">
              <Library className="w-3.5 h-3.5" />
              CourseHub decoupled snapshot integration
            </span>
            <Link to="/coursehub" className="link font-medium">
              View resources
            </Link>
          </div>
        </div>
      </section>

      {/* RECENTLY VIEWED (IF ANY) */}
      {recentlyViewed.length > 0 && (
        <section aria-labelledby="recent-heading">
          <div className="flex items-baseline justify-between gap-4 mb-3">
            <h2 id="recent-heading" className="section-title">
              Recently viewed
            </h2>
            <Link to="/my-space" className="link text-sm">
              My Space
            </Link>
          </div>
          <ul className="flex flex-wrap gap-2">
            {recentlyViewed.slice(0, 8).map((r) => (
              <li key={r.id}>
                <Link to={r.link} className="btn-secondary py-1.5 text-sm">
                  {r.title}
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}

      {/* CLOSING CTA */}
      <section className="rounded-2xl bg-navy-900 text-white px-6 py-8 sm:px-10 sm:py-10 flex flex-col md:flex-row md:items-center justify-between gap-6">
        <div className="max-w-xl">
          <p className="text-xs font-mono uppercase tracking-wider text-accent-200">
            Get Started
          </p>
          <h2 className="font-display text-2xl sm:text-3xl font-semibold text-white mt-1">
            Explore GIKI’s academic graph or launch your next project.
          </h2>
          <p className="mt-2 text-sm text-slate-300">
            Press <kbd className="px-1.5 py-0.5 rounded bg-navy-800 border border-navy-700 font-mono text-xs">Ctrl K</kbd> or{' '}
            <kbd className="px-1.5 py-0.5 rounded bg-navy-800 border border-navy-700 font-mono text-xs">/</kbd> anywhere
            to jump straight to courses, faculty, programs, or research topics.
          </p>
        </div>
        <div className="flex flex-wrap gap-3 shrink-0">
          <Link
            to="/graph"
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-md bg-white text-navy-950 font-medium text-sm hover:bg-slate-100 transition-colors"
          >
            <Share2 className="w-4 h-4" />
            Knowledge Graph
          </Link>
          <Link
            to="/my-space"
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-md bg-navy-800 text-white border border-navy-700 font-medium text-sm hover:bg-navy-700 transition-colors"
          >
            My Space
            <ArrowRight className="w-4 h-4" />
          </Link>
        </div>
      </section>
    </div>
  );
};

export default HomePage;
