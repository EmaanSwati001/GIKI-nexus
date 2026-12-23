import React, { useEffect, useState } from 'react';
import { Link, NavLink, useLocation } from 'react-router-dom';
import { Search, Menu, X, Bookmark, Bell } from 'lucide-react';
import { useNotificationFeed } from '../../hooks/useNotificationFeed';
import GikiSignIn from '../auth/GikiSignIn';

interface NavItem {
  label: string;
  to: string;
  /** Other path prefixes that count as this section */
  also?: string[];
}

const NAV: NavItem[] = [
  { label: 'Courses', to: '/courses', also: ['/coursehub'] },
  { label: 'Programs', to: '/programs' },
  { label: 'Faculty', to: '/faculty' },
  { label: 'Research', to: '/research', also: ['/graph'] },
  { label: 'Departments', to: '/units' },
  { label: 'Feed', to: '/feed' },
  { label: 'Teammates', to: '/projects', also: ['/profiles'] },
  { label: 'Assistant', to: '/assistant' },
];

function isActive(item: NavItem, path: string) {
  return [item.to, ...(item.also || [])].some((p) => path === p || path.startsWith(p + '/'));
}

export const TopNav: React.FC<{ onSearch: () => void }> = ({ onSearch }) => {
  const { pathname } = useLocation();
  const { unread } = useNotificationFeed();
  const [menuOpen, setMenuOpen] = useState(false);

  useEffect(() => {
    setMenuOpen(false);
  }, [pathname]);

  const isMac = typeof navigator !== 'undefined' && /Mac|iPhone|iPad/.test(navigator.platform);

  return (
    <header className="sticky top-0 z-40 bg-paper/90 backdrop-blur border-b border-slate-200">
      <div className="max-w-6xl mx-auto px-4 sm:px-6 h-14 flex items-center gap-3 xl:gap-4">
        <Link to="/" className="flex items-center gap-2 shrink-0 whitespace-nowrap" aria-label="GIKI Nexus home">
          <span className="w-7 h-7 rounded bg-accent-700 text-white grid place-items-center font-display font-semibold text-sm">N</span>
          <span className="font-display font-semibold text-slate-900 text-[17px]">GIKI Nexus</span>
        </Link>

        <nav className="hidden lg:flex items-center gap-0.5 xl:gap-1 shrink-0" aria-label="Main">
          {NAV.map((item) => {
            const active = isActive(item, pathname);
            return (
              <NavLink
                key={item.to}
                to={item.to}
                className={`px-1.5 xl:px-2.5 py-1.5 text-[13px] xl:text-sm rounded-md whitespace-nowrap transition-colors ${
                  active ? 'text-slate-900 font-medium bg-slate-900/5' : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                {item.label}
              </NavLink>
            );
          })}
        </nav>

        <div className="ml-auto flex items-center gap-1.5 sm:gap-2 shrink-0">
          <button
            onClick={onSearch}
            className="hidden sm:flex items-center gap-2 lg:w-auto xl:w-44 w-44 px-2.5 xl:px-3 py-1.5 text-sm text-slate-500 bg-white border border-slate-300 rounded-md hover:border-slate-400 whitespace-nowrap"
            aria-label="Search"
          >
            <Search className="w-4 h-4 shrink-0" />
            <span className="flex-1 text-left">Search</span>
            <kbd className="lg:hidden xl:inline text-[11px] text-slate-400 whitespace-nowrap">{isMac ? '⌘K' : 'Ctrl K'}</kbd>
          </button>
          <button onClick={onSearch} className="sm:hidden btn-ghost px-2" aria-label="Search">
            <Search className="w-5 h-5" />
          </button>

          <Link
            to="/my-space?tab=notifications"
            className="relative btn-ghost px-2"
            aria-label={unread > 0 ? `Notifications, ${unread} unread` : 'Notifications'}
            title="Notifications"
          >
            <Bell className="w-5 h-5" />
            {unread > 0 && (
              <span className="absolute -top-0.5 -right-0.5 min-w-[18px] h-[18px] px-1 rounded-full bg-rose-600 text-white text-[11px] font-semibold grid place-items-center">
                {unread > 9 ? '9+' : unread}
              </span>
            )}
          </Link>

          <Link
            to="/my-space"
            className="relative btn-ghost px-2"
            aria-label="My Space"
            title="My Space"
          >
            <Bookmark className="w-5 h-5" />
          </Link>

          <div className="hidden md:block">
            <GikiSignIn />
          </div>

          <button
            className="lg:hidden btn-ghost px-2"
            onClick={() => setMenuOpen((v) => !v)}
            aria-label={menuOpen ? 'Close menu' : 'Open menu'}
            aria-expanded={menuOpen}
          >
            {menuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
        </div>
      </div>

      {menuOpen && (
        <nav className="lg:hidden border-t border-slate-200 bg-paper px-4 py-3 space-y-1" aria-label="Main">
          {NAV.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={`block px-3 py-2 rounded-md text-sm ${
                isActive(item, pathname) ? 'bg-slate-900/5 font-medium text-slate-900' : 'text-slate-700'
              }`}
            >
              {item.label}
            </NavLink>
          ))}
          <div className="pt-2 md:hidden">
            <GikiSignIn />
          </div>
        </nav>
      )}
    </header>
  );
};

export default TopNav;
