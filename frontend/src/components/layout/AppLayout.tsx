import React, { useEffect, useState } from 'react';
import { Link, Outlet, useLocation } from 'react-router-dom';
import TopNav from './TopNav';
import CommandPalette from '../search/CommandPalette';

export const AppLayout: React.FC = () => {
  const [searchOpen, setSearchOpen] = useState(false);
  const { pathname } = useLocation();

  // ⌘K / Ctrl+K opens search; "/" too when not typing in a field
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const typing = /input|textarea|select/i.test((e.target as HTMLElement)?.tagName || '');
      if ((e.key === 'k' && (e.metaKey || e.ctrlKey)) || (e.key === '/' && !typing)) {
        e.preventDefault();
        setSearchOpen(true);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname]);

  return (
    <div className="min-h-screen flex flex-col">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:top-2 focus:left-2 focus:z-50 btn-secondary">
        Skip to content
      </a>
      <TopNav onSearch={() => setSearchOpen(true)} />
      <CommandPalette open={searchOpen} onClose={() => setSearchOpen(false)} />

      <main id="main" className="flex-1 w-full max-w-6xl mx-auto px-4 sm:px-6 py-8 sm:py-10">
        <Outlet />
      </main>

      <footer className="border-t border-slate-200">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 py-6 flex flex-col sm:flex-row gap-3 sm:items-center justify-between text-sm text-slate-500">
          <span>GIKI Nexus · Ghulam Ishaq Khan Institute</span>
          <nav className="flex flex-wrap gap-x-5 gap-y-1" aria-label="Footer">
            <Link to="/coursehub" className="hover:text-slate-800">CourseHub resources</Link>
            <Link to="/graph" className="hover:text-slate-800">Knowledge graph</Link>
            <a href="https://giki.edu.pk" target="_blank" rel="noopener noreferrer" className="hover:text-slate-800">giki.edu.pk</a>
            <a href="/docs" target="_blank" rel="noopener noreferrer" className="hover:text-slate-800">API</a>
          </nav>
        </div>
      </footer>
    </div>
  );
};

export default AppLayout;
