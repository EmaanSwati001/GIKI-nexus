import React, { useEffect, useRef, useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { Bookmark, CheckCircle2, ChevronDown, LogIn, LogOut, User, UserPlus } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';

/**
 * Navbar Login button & signed-in account menu.
 */
export const GikiSignIn: React.FC = () => {
  const { user, signOut } = useAuth();
  const { pathname } = useLocation();
  const [menuOpen, setMenuOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setMenuOpen(false);
  }, [pathname]);

  useEffect(() => {
    if (!menuOpen) return;
    const onDocClick = (e: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) {
        setMenuOpen(false);
      }
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setMenuOpen(false);
    };
    document.addEventListener('mousedown', onDocClick);
    window.addEventListener('keydown', onKey);
    return () => {
      document.removeEventListener('mousedown', onDocClick);
      window.removeEventListener('keydown', onKey);
    };
  }, [menuOpen]);

  if (!user) {
    return (
      <Link
        to="/login"
        className="inline-flex items-center justify-center gap-1.5 rounded-md bg-gold-500 hover:bg-gold-400 text-navy-950 font-semibold px-3.5 py-1.5 text-xs sm:text-sm transition-colors shadow-sm"
      >
        <LogIn className="w-4 h-4" />
        Login
      </Link>
    );
  }

  const initials = user.name
    .split(/\s+/)
    .map((w) => w[0])
    .slice(0, 2)
    .join('')
    .toUpperCase();

  return (
    <div className="relative" ref={menuRef}>
      <button
        type="button"
        onClick={() => setMenuOpen((v) => !v)}
        className="inline-flex items-center gap-2 px-2 py-1 rounded-md hover:bg-white/10 transition-colors text-sm"
        aria-expanded={menuOpen}
        aria-haspopup="menu"
        title={user.email}
      >
        <span
          className="w-7 h-7 rounded-full bg-gold-500/90 text-navy-950 grid place-items-center text-xs font-bold"
          aria-hidden
        >
          {initials || 'U'}
        </span>
        <span className="hidden xl:inline text-white font-medium max-w-[10rem] truncate">
          {user.name}
        </span>
        <ChevronDown className="w-3.5 h-3.5 text-slate-300" />
      </button>

      {menuOpen && (
        <div
          role="menu"
          className="absolute right-0 mt-2 w-72 rounded-xl bg-white border border-slate-200 shadow-card-hover py-2 z-50 text-sm"
        >
          <div className="px-4 py-2.5 border-b border-slate-100">
            <div className="flex items-center justify-between gap-2">
              <p className="font-medium text-slate-900 truncate">{user.name}</p>
              <span className="inline-flex items-center gap-1 text-[11px] font-medium text-teal-700 bg-teal-50 px-1.5 py-0.5 rounded">
                <CheckCircle2 className="w-3 h-3" />
                Signed in
              </span>
            </div>
            <p className="text-xs text-slate-500 truncate mt-0.5">{user.email}</p>
          </div>

          <div className="py-1.5 border-b border-slate-100">
            <p className="px-4 py-1 text-[11px] font-medium uppercase tracking-wider text-slate-400">
              Student Profiles
            </p>
            {user.profiles.length > 0 ? (
              user.profiles.map((p) => (
                <Link
                  key={p.id}
                  to={`/profiles/${p.id}`}
                  role="menuitem"
                  className="flex items-center justify-between px-4 py-1.5 text-slate-700 hover:bg-slate-50"
                >
                  <span className="inline-flex items-center gap-2 truncate">
                    <User className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                    <span className="truncate">{p.display_name}</span>
                  </span>
                  <span className="text-[11px] text-slate-400 font-mono">View</span>
                </Link>
              ))
            ) : (
              <Link
                to="/profiles/new?welcome=1"
                role="menuitem"
                className="flex items-center gap-2 px-4 py-1.5 text-accent-700 font-medium hover:bg-accent-50"
              >
                <UserPlus className="w-3.5 h-3.5 shrink-0" />
                <span>Complete student profile</span>
              </Link>
            )}
          </div>

          <div className="py-1">
            <Link
              to="/my-space"
              role="menuitem"
              className="flex items-center gap-2 px-4 py-1.5 text-slate-700 hover:bg-slate-50"
            >
              <Bookmark className="w-3.5 h-3.5 text-slate-400" />
              <span>My Space &amp; Notifications</span>
            </Link>
            <Link
              to="/login"
              role="menuitem"
              className="flex items-center gap-2 px-4 py-1.5 text-slate-700 hover:bg-slate-50"
            >
              <CheckCircle2 className="w-3.5 h-3.5 text-slate-400" />
              <span>Account Settings</span>
            </Link>
            <button
              type="button"
              role="menuitem"
              onClick={() => {
                setMenuOpen(false);
                signOut();
              }}
              className="w-full flex items-center gap-2 px-4 py-1.5 text-rose-700 hover:bg-rose-50 text-left"
            >
              <LogOut className="w-3.5 h-3.5" />
              <span>Sign out</span>
            </button>
          </div>
        </div>
      )}
    </div>
  );
};

export default GikiSignIn;
