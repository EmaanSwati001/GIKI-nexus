import React, { useEffect, useState } from 'react';
import { PageHeader } from '../components/ui/Page';
import { Link, useSearchParams } from 'react-router-dom';
import {
  Bookmark,
  Clock,
  ExternalLink,
  ChevronRight,
  Trash2,
  ShieldCheck,
  BookOpen,
  Users,
  Briefcase,
  Bell,
  CheckCheck,
  CheckCircle2,
  LogOut,
  User,
  UserPlus,
} from 'lucide-react';
import { useNotificationFeed } from '../hooks/useNotificationFeed';
import { useSaved } from '../context/SavedContext';
import { useAuth } from '../context/AuthContext';
import Badge from '../components/ui/Badge';
import EmptyState from '../components/ui/EmptyState';

export const MySpacePage: React.FC = () => {
  const {
    savedItems,
    toggleSave,
    recentlyViewed,
  } = useSaved();
  const { config, user, signOut } = useAuth();

  const [searchParams, setSearchParams] = useSearchParams();
  const initialTab = searchParams.get('tab');
  const [activeTab, setActiveTab] = useState<'notifications' | 'saved' | 'recent'>(
    initialTab === 'notifications' || initialTab === 'recent' ? initialTab : 'saved'
  );
  useEffect(() => {
    const t = searchParams.get('tab');
    if (t === 'notifications' || t === 'saved' || t === 'recent') {
      setActiveTab(t);
    }
  }, [searchParams]);
  const selectTab = (tab: 'notifications' | 'saved' | 'recent') => {
    setActiveTab(tab);
    setSearchParams(tab === 'saved' ? {} : { tab }, { replace: true });
  };
  const feed = useNotificationFeed(false);

  return (
    <div className="space-y-6 max-w-4xl">
      <PageHeader
        back={{ to: '/', label: 'Home' }}
        title="My Space"
        description="Your notifications, saved items, and recently viewed pages."
      />

      {/* Account Status */}
      {user ? (
        <div className="card p-4 sm:p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="space-y-1.5 min-w-0">
            <div className="flex items-center gap-2 flex-wrap">
              <span className="font-medium text-slate-900">{user.name}</span>
              <span className="badge bg-teal-50 text-teal-800 border border-teal-200">
                <CheckCircle2 className="w-3 h-3" />
                Signed in
              </span>
            </div>
            <p className="text-xs text-slate-500">{user.email}</p>
            <div className="flex flex-wrap items-center gap-2 pt-1">
              {user.profiles.length > 0 ? (
                user.profiles.map((p) => (
                  <Link
                    key={p.id}
                    to={`/profiles/${p.id}`}
                    className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-accent-50 text-accent-800 border border-accent-200 text-xs font-medium hover:bg-accent-100"
                  >
                    <User className="w-3 h-3" />
                    {p.display_name}
                  </Link>
                ))
              ) : (
                <Link
                  to="/profiles/new?welcome=1"
                  className="inline-flex items-center gap-1.5 text-xs font-medium text-accent-700 hover:underline"
                >
                  <UserPlus className="w-3.5 h-3.5" />
                  Create your GIKI profile
                </Link>
              )}
            </div>
          </div>

          <button
            type="button"
            onClick={signOut}
            className="btn-secondary text-xs py-1.5 px-3 shrink-0 self-start sm:self-center"
          >
            <LogOut className="w-3.5 h-3.5" />
            Sign out
          </button>
        </div>
      ) : (
        <div className="card p-4 sm:p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-surface-50">
          <div>
            <p className="text-sm font-medium text-slate-900">
              Log in with your email &amp; password
            </p>
            <p className="text-xs text-slate-600 mt-0.5">
              Access your student profile, project teams, and notifications from any device without
              managing ownership keys.
            </p>
          </div>
          <div className="flex items-center gap-2 shrink-0">
            <Link to="/login" className="btn-secondary text-xs py-2 px-3">
              Log in
            </Link>
            <Link to="/signup" className="btn-primary text-xs py-2 px-3">
              Sign up
            </Link>
          </div>
        </div>
      )}

      {/* Tabs */}
      <div className="flex items-center gap-6 border-b border-slate-200 text-sm" role="tablist">
        <button
          onClick={() => selectTab('notifications')}
          className={`-mb-px pb-2.5 border-b-2 transition-colors flex items-center gap-1.5 ${
            activeTab === 'notifications'
              ? 'border-accent-700 text-slate-900 font-medium' : 'border-transparent text-slate-500 hover:text-slate-800'
          }`}
        >
          <Bell className="w-3.5 h-3.5" />
          <span>Notifications</span>
          <span
            className={`px-1.5 py-0.2 rounded-full text-xs ${
              feed.unread > 0 ? 'bg-rose-600 text-white' : 'bg-slate-100 text-slate-600'
            }`}
          >
            {feed.unread}
          </span>
        </button>

        <button
          onClick={() => selectTab('saved')}
          className={`-mb-px pb-2.5 border-b-2 transition-colors flex items-center gap-1.5 ${
            activeTab === 'saved'
              ? 'border-accent-700 text-slate-900 font-medium' : 'border-transparent text-slate-500 hover:text-slate-800'
          }`}
        >
          <Bookmark className="w-3.5 h-3.5" />
          <span>Saved Items</span>
          <span className="px-1.5 rounded-full text-xs bg-slate-100 text-slate-600">
            {savedItems.length}
          </span>
        </button>

        <button
          onClick={() => selectTab('recent')}
          className={`-mb-px pb-2.5 border-b-2 transition-colors flex items-center gap-1.5 ${
            activeTab === 'recent'
              ? 'border-accent-700 text-slate-900 font-medium' : 'border-transparent text-slate-500 hover:text-slate-800'
          }`}
        >
          <Clock className="w-3.5 h-3.5" />
          <span>Recently Viewed</span>
          <span className="px-1.5 rounded-full text-xs bg-slate-100 text-slate-600">
            {recentlyViewed.length}
          </span>
        </button>
      </div>

      {/* Notifications Tab */}
      {activeTab === 'notifications' && (
        <div className="space-y-3">
          {!feed.hasIdentities ? (
            <EmptyState
              icon={Bell}
              title="No profile to show notifications for"
              description="Log in or create a contributor profile to see project requests and team updates here."
            />
          ) : feed.items.length === 0 ? (
            <EmptyState
              icon={Bell}
              title={feed.loading ? 'Loading notifications…' : 'No notifications yet'}
              description="You'll see join requests, approvals, and team changes for your profiles here."
            />
          ) : (
            <>
              <div className="flex justify-end">
                <button
                  onClick={feed.markAllRead}
                  disabled={feed.unread === 0}
                  className="btn-secondary text-sm py-1.5 flex items-center gap-1.5 disabled:opacity-50"
                >
                  <CheckCheck className="w-3.5 h-3.5" /> Mark all as read
                </button>
              </div>
              {feed.items.map((n) => (
                <div
                  key={n.id}
                  data-testid="notification-item"
                  className={`card p-4 flex items-start gap-3 ${n.is_read ? '' : 'border-sky-300 bg-sky-50/40'}`}
                >
                  <Bell className={`w-4 h-4 mt-0.5 flex-shrink-0 ${n.is_read ? 'text-slate-300' : 'text-sky-600'}`} />
                  <div className="flex-1 min-w-0 space-y-1">
                    <p className="text-sm text-slate-800">{n.message}</p>
                    <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-slate-400">
                      <span>For {n.profileLabel}</span>
                      <span>{new Date(n.created_at).toLocaleString()}</span>
                      {n.project_id && (
                        <Link to={`/projects/${n.project_id}`} className="text-sky-700 hover:underline font-medium">
                          {n.kind === 'INTEREST_RECEIVED' ? 'Review / Accept / Reject →' : 'View project →'}
                        </Link>
                      )}
                      {(n.kind === 'POST_COMMENTED' || n.kind === 'POST_LIKED') && (
                        <Link to="/feed" className="text-sky-700 hover:underline font-medium">
                          View Feed →
                        </Link>
                      )}
                    </div>
                  </div>
                  {!n.is_read && <Badge variant="sky" size="sm">New</Badge>}
                </div>
              ))}
            </>
          )}
        </div>
      )}

      {/* Saved Items Tab */}
      {activeTab === 'saved' && (
        <div className="space-y-3">
          {savedItems.length === 0 ? (
            <EmptyState
              icon={Bookmark}
              title="No saved items yet"
              description="Click the bookmark icon on any course, faculty profile, or project to save it here for fast access."
            />
          ) : (
            savedItems.map((item) => (
              <div
                key={item.id}
                className="card p-4 flex items-center justify-between gap-4 hover:border-slate-300 transition-all"
              >
                <div className="min-w-0 flex-1">
                  <div className="flex items-center gap-2 mb-1">
                    <Badge variant={item.type === 'course' ? 'sky' : 'teal'} size="sm">
                      {item.type}
                    </Badge>
                    <span className="text-xs text-slate-400">
                      Saved {new Date(item.savedAt).toLocaleDateString()}
                    </span>
                  </div>

                  <Link
                    to={item.link}
                    className="text-sm font-semibold text-slate-900 hover:text-sky-700 transition-colors block truncate"
                  >
                    {item.title}
                  </Link>

                  {item.subtitle && (
                    <p className="text-sm text-slate-500 mt-0.5 truncate">{item.subtitle}</p>
                  )}
                </div>

                <div className="flex items-center gap-2 flex-shrink-0">
                  <Link to={item.link} className="btn-secondary text-sm py-1 px-2.5">
                    View
                  </Link>
                  <button
                    onClick={() => toggleSave(item)}
                    className="p-1.5 text-slate-400 hover:text-rose-600 rounded-lg transition-colors"
                    title="Remove from saved"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
            ))
          )}
        </div>
      )}

      {/* Recently Viewed Tab */}
      {activeTab === 'recent' && (
        <div className="space-y-3">
          {recentlyViewed.length === 0 ? (
            <EmptyState
              icon={Clock}
              title="No recently viewed pages"
              description="Pages you visit will automatically appear here for easy history tracking."
            />
          ) : (
            recentlyViewed.map((item) => (
              <Link
                key={item.id}
                to={item.link}
                className="card card-hover p-4 flex items-center justify-between gap-4 block"
              >
                <div className="min-w-0 flex-1">
                  <div className="flex items-center gap-2 mb-1">
                    <Badge variant={item.type === 'course' ? 'sky' : 'teal'} size="sm">
                      {item.type}
                    </Badge>
                  </div>
                  <h4 className="text-sm font-semibold text-slate-900 truncate">{item.title}</h4>
                  {item.subtitle && (
                    <p className="text-sm text-slate-500 mt-0.5 truncate">{item.subtitle}</p>
                  )}
                </div>
                <ChevronRight className="w-4 h-4 text-slate-400" />
              </Link>
            ))
          )}
        </div>
      )}
    </div>
  );
};

export default MySpacePage;
