import React, { useEffect, useMemo, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Search, CornerDownLeft } from 'lucide-react';
import { searchAcademic } from '../../services/api';

interface Result {
  key: string;
  group: string;
  title: string;
  subtitle?: string;
  to: string;
}

const PAGES: Result[] = [
  { key: 'p-courses', group: 'Go to', title: 'Courses', to: '/courses' },
  { key: 'p-programs', group: 'Go to', title: 'Programs', to: '/programs' },
  { key: 'p-faculty', group: 'Go to', title: 'Faculty', to: '/faculty' },
  { key: 'p-research', group: 'Go to', title: 'Research areas', to: '/research' },
  { key: 'p-units', group: 'Go to', title: 'Departments', to: '/units' },
  { key: 'p-projects', group: 'Go to', title: 'Teammates: projects', to: '/projects' },
  { key: 'p-profiles', group: 'Go to', title: 'Teammates: students', to: '/profiles' },
  { key: 'p-assistant', group: 'Go to', title: 'Ask the assistant', to: '/assistant' },
  { key: 'p-myspace', group: 'Go to', title: 'My Space', to: '/my-space' },
  { key: 'p-login', group: 'Go to', title: 'Sign in / Sign up with Google', to: '/login' },
];

const GROUP_LABEL: Record<string, string> = {
  course: 'Courses',
  faculty: 'Faculty',
  research_area: 'Research areas',
  unit: 'Departments',
  program: 'Programs',
};

function pathFor(type: string, id: string, title: string): string {
  switch (type) {
    case 'course':
      return `/courses/${encodeURIComponent(id)}`;
    case 'faculty':
      return `/faculty/${encodeURIComponent(id)}`;
    case 'program':
      return `/programs/${encodeURIComponent(id)}`;
    case 'unit':
      return `/units?unit=${encodeURIComponent(id)}`;
    case 'research_area':
      return `/research?search=${encodeURIComponent(title)}`;
    default:
      return `/search?q=${encodeURIComponent(title)}`;
  }
}

/** Global search (⌘K / Ctrl+K): pages plus live results across the catalog. */
export const CommandPalette: React.FC<{ open: boolean; onClose: () => void }> = ({ open, onClose }) => {
  const navigate = useNavigate();
  const inputRef = useRef<HTMLInputElement>(null);
  const [query, setQuery] = useState('');
  const [results, setResults] = useState<Result[]>([]);
  const [active, setActive] = useState(0);

  useEffect(() => {
    if (open) {
      setQuery('');
      setResults([]);
      setActive(0);
      setTimeout(() => inputRef.current?.focus(), 0);
    }
  }, [open]);

  // Debounced catalog search
  useEffect(() => {
    const q = query.trim();
    if (q.length < 2) {
      setResults([]);
      return;
    }
    const timer = window.setTimeout(() => {
      searchAcademic(q, 12)
        .then((hits) =>
          setResults(
            hits.map((h) => ({
              key: `${h.entity_type}-${h.id}`,
              group: GROUP_LABEL[h.entity_type] || 'Results',
              title: h.title,
              subtitle: h.subtitle,
              to: pathFor(h.entity_type, h.id, h.title),
            }))
          )
        )
        .catch(() => setResults([]));
    }, 180);
    return () => window.clearTimeout(timer);
  }, [query]);

  const items = useMemo(() => {
    const q = query.trim().toLowerCase();
    const pages = PAGES.filter((p) => !q || p.title.toLowerCase().includes(q));
    const all = [...results, ...pages];
    if (q.length >= 2) {
      all.push({ key: 'all', group: 'Search', title: `See all results for “${query.trim()}”`, to: `/search?q=${encodeURIComponent(query.trim())}` });
    }
    return all;
  }, [query, results]);

  useEffect(() => {
    setActive(0);
  }, [items.length]);

  if (!open) return null;

  const go = (r?: Result) => {
    if (!r) return;
    onClose();
    navigate(r.to);
  };

  const onKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      setActive((i) => Math.min(i + 1, items.length - 1));
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      setActive((i) => Math.max(i - 1, 0));
    } else if (e.key === 'Enter') {
      e.preventDefault();
      go(items[active]);
    } else if (e.key === 'Escape') {
      onClose();
    }
  };

  let lastGroup = '';
  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center px-4 pt-[12vh]" role="dialog" aria-modal="true" aria-label="Search">
      <div className="absolute inset-0 bg-slate-900/30" onClick={onClose} />
      <div className="relative w-full max-w-xl bg-white rounded-lg border border-slate-200 shadow-xl overflow-hidden">
        <div className="flex items-center gap-3 px-4 border-b border-slate-200">
          <Search className="w-4 h-4 text-slate-400" />
          <input
            ref={inputRef}
            autoFocus
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={onKeyDown}
            placeholder="Search courses, faculty, research, programs…"
            className="flex-1 py-3.5 text-sm bg-transparent outline-none placeholder:text-slate-400"
            aria-label="Search"
          />
          <kbd className="text-[11px] text-slate-400 border border-slate-200 rounded px-1.5 py-0.5">Esc</kbd>
        </div>
        <ul className="max-h-[50vh] overflow-y-auto py-2" role="listbox">
          {items.map((r, i) => {
            const header = r.group !== lastGroup ? r.group : null;
            lastGroup = r.group;
            return (
              <React.Fragment key={r.key}>
                {header && <li className="px-4 pt-2 pb-1 eyebrow">{header}</li>}
                <li
                  role="option"
                  aria-selected={i === active}
                  onMouseEnter={() => setActive(i)}
                  onClick={() => go(r)}
                  className={`mx-2 px-3 py-2 rounded-md cursor-pointer flex items-center justify-between gap-3 ${
                    i === active ? 'bg-accent-50 text-accent-900' : 'text-slate-700'
                  }`}
                >
                  <span className="min-w-0">
                    <span className="block text-sm truncate">{r.title}</span>
                    {r.subtitle && <span className="block text-xs text-slate-500 truncate">{r.subtitle}</span>}
                  </span>
                  {i === active && <CornerDownLeft className="w-3.5 h-3.5 shrink-0 text-accent-700" />}
                </li>
              </React.Fragment>
            );
          })}
          {items.length === 0 && <li className="px-4 py-6 text-sm text-slate-500 text-center">No matches.</li>}
        </ul>
      </div>
    </div>
  );
};

export default CommandPalette;
