import React, { useState } from 'react';
import { PageHeader } from '../components/ui/Page';
import { Link } from 'react-router-dom';
import {
  Bookmark,
  Clock,
  Key,
  Trash2,
  ExternalLink,
  ChevronRight,
  ShieldCheck,
  BookOpen,
  Users,
  Briefcase,
  Copy,
  Check,
  Bell,
  CheckCheck,
} from 'lucide-react';
import { useNotificationFeed } from '../hooks/useNotificationFeed';
import { useSaved, StoredKey } from '../context/SavedContext';
import Badge from '../components/ui/Badge';
import EmptyState from '../components/ui/EmptyState';

export const MySpacePage: React.FC = () => {
  const {
    savedItems,
    toggleSave,
    recentlyViewed,
    storedKeys,
    removeKey,
  } = useSaved();

  const [activeTab, setActiveTab] = useState<'notifications' | 'saved' | 'recent' | 'keys'>('saved');
  const feed = useNotificationFeed(false);
  const [copiedKey, setCopiedKey] = useState<string | null>(null);

  const handleCopyKey = (key: string) => {
    navigator.clipboard.writeText(key);
    setCopiedKey(key);
    setTimeout(() => setCopiedKey(null), 2000);
  };

  return (
    <div className="space-y-6 max-w-4xl">
      <PageHeader
        title="My Space"
        description="Your notifications, saved items, recently viewed pages and the keys for profiles and projects you created. Saved items and keys are stored in this browser."
      />

      {/* Tabs */}
      <div className="flex items-center gap-6 border-b border-slate-200 text-sm" role="tablist">
        <button
          onClick={() => setActiveTab('notifications')}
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
          onClick={() => setActiveTab('saved')}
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
          onClick={() => setActiveTab('recent')}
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

        <button
          onClick={() => setActiveTab('keys')}
          className={`-mb-px pb-2.5 border-b-2 transition-colors flex items-center gap-1.5 ${
            activeTab === 'keys'
              ? 'border-accent-700 text-slate-900 font-medium' : 'border-transparent text-slate-500 hover:text-slate-800'
          }`}
        >
          <Key className="w-3.5 h-3.5" />
          <span>Ownership Keys</span>
          <span className="px-1.5 rounded-full text-xs bg-slate-100 text-slate-600">
            {storedKeys.length}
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
              description="Create a student profile (its key is saved in this browser) or sign in with your GIKI account to see requests and team updates here."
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
                          View project →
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

      {/* Ownership Keys Tab */}
      {activeTab === 'keys' && (
        <div className="space-y-4">
          <div className="p-4 rounded-xl bg-slate-100 border border-slate-200 text-sm text-slate-700 space-y-1">
            <div className="flex items-center gap-1.5 font-semibold text-slate-900">
              <Key className="w-3.5 h-3.5 text-slate-700" />
              <span>Prototype Key Vault</span>
            </div>
            <p className="leading-relaxed">
              These 128-bit keys were issued when you published student profiles or projects. They are stored
              securely in your local browser storage and used to authorize profile updates, interest approvals,
              and project management.
            </p>
          </div>

          {storedKeys.length === 0 ? (
            <EmptyState
              icon={Key}
              title="No ownership keys stored"
              description="Keys generated when you create a profile or project will automatically be stored in this vault."
            />
          ) : (
            <div className="space-y-3">
              {storedKeys.map((keyInfo) => (
                <div key={keyInfo.entityId} className="card p-5 space-y-3">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <div className="flex items-center gap-2 mb-1">
                        <Badge
                          variant={keyInfo.entityType === 'profile' ? 'teal' : 'sky'}
                          size="sm"
                        >
                          {keyInfo.entityType} Owner
                        </Badge>
                        <span className="text-xs text-slate-400 font-mono">
                          ID: {keyInfo.entityId}
                        </span>
                      </div>
                      <h4 className="text-sm font-semibold text-slate-900">{keyInfo.title}</h4>
                    </div>

                    <button
                      onClick={() => removeKey(keyInfo.entityId)}
                      className="p-1 text-slate-400 hover:text-rose-600 transition-colors"
                      title="Remove key from vault"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>

                  <div className="p-3 rounded-lg bg-slate-900 text-white flex items-center justify-between gap-3">
                    <span className="font-mono text-sm text-sky-400 truncate select-all">
                      {keyInfo.key}
                    </span>
                    <button
                      onClick={() => handleCopyKey(keyInfo.key)}
                      className="p-1 text-slate-300 hover:text-white transition-colors flex-shrink-0"
                      title="Copy key"
                    >
                      {copiedKey === keyInfo.key ? (
                        <Check className="w-3.5 h-3.5 text-emerald-400" />
                      ) : (
                        <Copy className="w-3.5 h-3.5" />
                      )}
                    </button>
                  </div>

                  <div className="flex items-center justify-between text-sm pt-1">
                    <span className="text-xs text-slate-400">
                      Saved {new Date(keyInfo.createdAt).toLocaleDateString()}
                    </span>
                    <Link
                      to={
                        keyInfo.entityType === 'profile'
                          ? `/profiles/${keyInfo.entityId}`
                          : `/projects/${keyInfo.entityId}`
                      }
                      className="text-sky-700 hover:underline font-medium"
                    >
                      Manage {keyInfo.entityType} →
                    </Link>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default MySpacePage;
