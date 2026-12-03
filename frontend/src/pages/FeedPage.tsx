import React, { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Heart,
  MessageCircle,
  Send,
  Trash2,
  FolderGit2,
  ArrowUpRight,
  Flame,
  Clock,
  Hash,
  X,
} from 'lucide-react';
import {
  getFeedPosts,
  createFeedPost,
  deleteFeedPost,
  toggleFeedLike,
  getFeedReplies,
  createFeedReply,
  toggleFeedReplyLike,
  deleteFeedReply,
  getProjects,
} from '../services/api';
import { useSaved } from '../context/SavedContext';
import { useAuth } from '../context/AuthContext';
import { useDebounced } from '../hooks/usePaged';
import Badge from '../components/ui/Badge';
import SearchInput from '../components/ui/SearchInput';
import LoadingSpinner from '../components/ui/LoadingSpinner';
import ErrorMessage from '../components/ui/ErrorMessage';
import EmptyState from '../components/ui/EmptyState';
import TeammatesHeader from '../components/teammates/TeammatesHeader';
import { PROJECT_TYPES, PROJECT_TYPE_MAP } from '../components/teammates/projectCategories';
import type { FeedPost, FeedPostKind, FeedReply, Project, ProjectType } from '../types';

const POST_KINDS: { value: FeedPostKind; label: string }[] = [
  { value: 'PITCH', label: 'Idea Pitch' },
  { value: 'RECRUITING', label: 'Recruiting' },
  { value: 'MILESTONE', label: 'Progress Update' },
  { value: 'SHOWCASE', label: 'Showcase' },
  { value: 'QUESTION', label: 'Question' },
];

const KIND_LABELS: Record<string, string> = {
  PITCH: 'Idea Pitch',
  RECRUITING: 'Recruiting',
  MILESTONE: 'Progress Update',
  SHOWCASE: 'Showcase',
  QUESTION: 'Question',
};

function timeAgo(iso: string): string {
  const diffSec = Math.max(0, Math.floor((Date.now() - new Date(iso).getTime()) / 1000));
  if (diffSec < 60) return 'Just now';
  if (diffSec < 3600) return `${Math.floor(diffSec / 60)}m`;
  if (diffSec < 86400) return `${Math.floor(diffSec / 3600)}h`;
  return `${Math.floor(diffSec / 86400)}d`;
}

function getBrowserVoterId(primaryProfileId?: string): string {
  if (primaryProfileId) return primaryProfileId;
  const key = 'giki_nexus_feed_voter';
  let existing = localStorage.getItem(key);
  if (!existing) {
    existing = `anon_${Math.random().toString(36).slice(2, 12)}`;
    localStorage.setItem(key, existing);
  }
  return existing;
}

export const FeedPage: React.FC = () => {
  const { storedKeys } = useSaved();
  const { user, ownsProfile, refresh } = useAuth();

  const savedProfiles = useMemo(
    () => storedKeys.filter((k) => k.entityType === 'profile'),
    [storedKeys]
  );
  const authProfiles = user?.profiles || [];
  const availableProfiles = useMemo(() => {
    const map = new Map<string, { id: string; label: string; key: string }>();
    for (const sp of savedProfiles) {
      map.set(sp.entityId, { id: sp.entityId, label: sp.title, key: sp.key });
    }
    for (const ap of authProfiles) {
      if (!map.has(ap.id)) {
        map.set(ap.id, { id: ap.id, label: ap.display_name, key: '' });
      }
    }
    return Array.from(map.values());
  }, [savedProfiles, authProfiles]);

  const [authorId, setAuthorId] = useState(availableProfiles[0]?.id || '');
  const [manualKey, setManualKey] = useState('');
  useEffect(() => {
    if (!authorId && availableProfiles.length > 0) {
      setAuthorId(availableProfiles[0].id);
    }
  }, [availableProfiles, authorId]);

  const activeAuthorKey = useMemo(() => {
    const found = availableProfiles.find((p) => p.id === authorId.trim());
    return found?.key || manualKey.trim();
  }, [availableProfiles, authorId, manualKey]);
  const effectiveAuthorId = authorId.trim() || (user ? 'auto' : '');
  const canActAsAuthor =
    (Boolean(authorId.trim()) && (Boolean(activeAuthorKey) || ownsProfile(authorId.trim()))) ||
    Boolean(user);
  const voterKey = getBrowserVoterId(availableProfiles[0]?.id || (user ? `user:${user.email}` : undefined));

  // Composer state
  const [postType, setPostType] = useState<ProjectType>('FYP');
  const [postKind, setPostKind] = useState<FeedPostKind>('PITCH');
  const [content, setContent] = useState('');
  const [tagsStr, setTagsStr] = useState('');
  const [linkedProjectId, setLinkedProjectId] = useState('');
  const [openProjects, setOpenProjects] = useState<Project[]>([]);
  const [posting, setPosting] = useState(false);
  const [postError, setPostError] = useState<string | null>(null);

  // Feed stream & filters
  const [filterType, setFilterType] = useState('');
  const [filterKind, setFilterKind] = useState('');
  const [filterTag, setFilterTag] = useState('');
  const [sort, setSort] = useState<'latest' | 'popular'>('latest');
  const [search, setSearch] = useState('');
  const q = useDebounced(search.trim());

  const [posts, setPosts] = useState<FeedPost[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Expanded threads & replies
  const [openThreads, setOpenThreads] = useState<Record<string, boolean>>({});
  const [threadReplies, setThreadReplies] = useState<Record<string, FeedReply[]>>({});
  const [replyText, setReplyText] = useState<Record<string, string>>({});
  const [replySubmitting, setReplySubmitting] = useState<Record<string, boolean>>({});

  useEffect(() => {
    getProjects({ status: 'OPEN', limit: 30 })
      .then((res) => setOpenProjects(res.items || []))
      .catch(() => {});
  }, []);

  const fetchFeed = async (skip = 0, append = false) => {
    if (append) setLoadingMore(true);
    else setLoading(true);
    setError(null);
    try {
      const res = await getFeedPosts({
        project_type: filterType || undefined,
        post_kind: filterKind || undefined,
        tag: filterTag || undefined,
        search: q || undefined,
        sort,
        voter_key: voterKey,
        skip,
        limit: 15,
      });
      setTotal(res.total);
      setPosts((prev) => (append ? [...prev, ...res.items] : res.items));
    } catch (err: any) {
      setError(err.message || 'Failed to load project feed');
    } finally {
      setLoading(false);
      setLoadingMore(false);
    }
  };

  useEffect(() => {
    fetchFeed(0, false);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [filterType, filterKind, filterTag, q, sort]);

  const handleCreatePost = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!effectiveAuthorId || !content.trim()) return;
    setPosting(true);
    setPostError(null);
    const parsedTags = tagsStr
      .split(/[,\s]+/)
      .map((t) => t.trim().replace(/^#/, ''))
      .filter(Boolean);
    try {
      const created = await createFeedPost(
        {
          author_profile_id: effectiveAuthorId,
          project_id: linkedProjectId || null,
          project_type: postType,
          post_kind: postKind,
          content: content.trim(),
          tags: parsedTags,
        },
        activeAuthorKey
      );
      setPosts((prev) => [created, ...prev]);
      setTotal((t) => t + 1);
      setContent('');
      setTagsStr('');
      setLinkedProjectId('');
      if (effectiveAuthorId === 'auto') {
        await refresh();
        setAuthorId(created.author_profile_id);
      }
    } catch (err: any) {
      setPostError(err.message || 'Could not publish post');
    } finally {
      setPosting(false);
    }
  };

  const handleToggleLike = async (postId: string) => {
    try {
      const res = await toggleFeedLike(postId, voterKey);
      setPosts((prev) =>
        prev.map((p) =>
          p.id === postId
            ? { ...p, liked_by_me: res.liked, likes_count: res.likes_count }
            : p
        )
      );
    } catch (err: any) {
      alert(err.message || 'Could not update post like');
    }
  };

  const handleToggleThread = async (post: FeedPost) => {
    const nextOpen = !openThreads[post.id];
    setOpenThreads((prev) => ({ ...prev, [post.id]: nextOpen }));
    if (nextOpen && !threadReplies[post.id]) {
      try {
        const list = await getFeedReplies(post.id, voterKey);
        setThreadReplies((prev) => ({ ...prev, [post.id]: list }));
      } catch {
        setThreadReplies((prev) => ({ ...prev, [post.id]: post.replies_preview || [] }));
      }
    }
  };

  const handleSendReply = async (e: React.FormEvent, postId: string) => {
    e.preventDefault();
    const text = (replyText[postId] || '').trim();
    if (!text || !effectiveAuthorId) return;
    setReplySubmitting((prev) => ({ ...prev, [postId]: true }));
    try {
      const rep = await createFeedReply(
        postId,
        { author_profile_id: effectiveAuthorId, content: text },
        activeAuthorKey
      );
      setThreadReplies((prev) => {
        const existing =
          prev[postId] ?? posts.find((p) => p.id === postId)?.replies_preview ?? [];
        return {
          ...prev,
          [postId]: [...existing, rep],
        };
      });
      setPosts((prev) =>
        prev.map((p) =>
          p.id === postId
            ? {
                ...p,
                replies_count: p.replies_count + 1,
                replies_preview: [...(p.replies_preview || []), rep].slice(-3),
              }
            : p
        )
      );
      setReplyText((prev) => ({ ...prev, [postId]: '' }));
      if (effectiveAuthorId === 'auto') {
        await refresh();
        setAuthorId(rep.author_profile_id);
      }
    } catch (err: any) {
      alert(err.message || 'Failed to post reply');
    } finally {
      setReplySubmitting((prev) => ({ ...prev, [postId]: false }));
    }
  };

  const handleToggleReplyLike = async (postId: string, replyId: string) => {
    try {
      const res = await toggleFeedReplyLike(replyId, voterKey);
      const updateList = (list: FeedPost['replies_preview']) =>
        list.map((r) =>
          r.id === replyId
            ? { ...r, liked_by_me: res.liked, likes_count: res.likes_count }
            : r
        );
      setThreadReplies((prev) =>
        prev[postId] ? { ...prev, [postId]: updateList(prev[postId]) } : prev
      );
      setPosts((prev) =>
        prev.map((p) =>
          p.id === postId
            ? { ...p, replies_preview: updateList(p.replies_preview || []) }
            : p
        )
      );
    } catch (err: any) {
      alert(err.message || 'Could not update reply like');
    }
  };

  const handleDeleteReply = async (postId: string, replyId: string, repAuthorId: string) => {
    if (!window.confirm('Delete this reply?')) return;
    const saved = availableProfiles.find((p) => p.id === repAuthorId);
    const key = saved?.key || (repAuthorId === authorId.trim() ? activeAuthorKey : '');
    try {
      await deleteFeedReply(replyId, key);
      setThreadReplies((prev) =>
        prev[postId]
          ? { ...prev, [postId]: prev[postId].filter((r) => r.id !== replyId) }
          : prev
      );
      setPosts((prev) =>
        prev.map((p) =>
          p.id === postId
            ? {
                ...p,
                replies_count: Math.max(0, p.replies_count - 1),
                replies_preview: (p.replies_preview || []).filter((r) => r.id !== replyId),
              }
            : p
        )
      );
    } catch (err: any) {
      alert(err.message || 'Could not delete reply');
    }
  };

  const handleDeletePost = async (postId: string, postAuthorId: string) => {
    if (!window.confirm('Delete this post?')) return;
    const saved = availableProfiles.find((p) => p.id === postAuthorId);
    const key = saved?.key || '';
    try {
      await deleteFeedPost(postId, key);
      setPosts((prev) => prev.filter((p) => p.id !== postId));
      setTotal((t) => Math.max(0, t - 1));
    } catch (err: any) {
      alert(err.message || 'Could not delete post');
    }
  };

  return (
    <div>
      <TeammatesHeader />

      <div className="max-w-2xl mx-auto space-y-6 pb-12">
        {/* Composer Card */}
        <form onSubmit={handleCreatePost} className="panel space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-sm font-semibold text-slate-900">Share on the Project Feed</h2>
            {availableProfiles.length > 0 ? (
              <div className="flex items-center gap-2 text-xs text-slate-600">
                <span>Posting as</span>
                <select
                  value={authorId}
                  onChange={(e) => setAuthorId(e.target.value)}
                  className="input-field py-1 px-2 text-xs bg-white w-auto"
                >
                  {availableProfiles.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.label}
                    </option>
                  ))}
                </select>
              </div>
            ) : user ? (
              <span className="text-xs text-slate-600">
                Posting as <strong className="text-slate-900">{user.name || user.email}</strong>
              </span>
            ) : (
              <Link to="/profiles/new" className="text-xs font-medium text-accent-700 hover:underline">
                Create a student profile to post →
              </Link>
            )}
          </div>

          {!authorId && !user && (
            <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-600">
              <span>Log in or sign up to post updates and reply on the Project Feed.</span>
              <div className="flex items-center gap-2 shrink-0">
                <Link to="/login" className="font-medium text-accent-700 hover:underline">
                  Log in
                </Link>
                <span>·</span>
                <Link to="/signup" className="font-medium text-accent-700 hover:underline">
                  Sign up
                </Link>
              </div>
            </div>
          )}

          <textarea
            rows={3}
            value={content}
            onChange={(e) => setContent(e.target.value)}
            maxLength={1200}
            placeholder="Pitch an FYP or research idea, share a course project milestone, or ask for teammates..."
            className="input-field text-sm py-2.5 resize-none"
          />

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
            <select
              value={postType}
              onChange={(e) => setPostType(e.target.value as ProjectType)}
              aria-label="Project category"
              className="input-field text-xs py-1.5 bg-white"
            >
              {PROJECT_TYPES.map((pt) => (
                <option key={pt.value} value={pt.value}>
                  {pt.shortLabel}
                </option>
              ))}
            </select>

            <select
              value={postKind}
              onChange={(e) => setPostKind(e.target.value as FeedPostKind)}
              aria-label="Post type"
              className="input-field text-xs py-1.5 bg-white"
            >
              {POST_KINDS.map((k) => (
                <option key={k.value} value={k.value}>
                  {k.label}
                </option>
              ))}
            </select>

            <select
              value={linkedProjectId}
              onChange={(e) => {
                const pid = e.target.value;
                setLinkedProjectId(pid);
                const found = openProjects.find((pr) => pr.id === pid);
                if (found?.project_type) setPostType(found.project_type);
              }}
              aria-label="Link project"
              className="input-field text-xs py-1.5 bg-white"
            >
              <option value="">No linked project (standalone)</option>
              {openProjects.map((pr) => (
                <option key={pr.id} value={pr.id}>
                  Link: {pr.title}
                </option>
              ))}
            </select>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
            <input
              type="text"
              value={tagsStr}
              onChange={(e) => setTagsStr(e.target.value)}
              placeholder="#tags (e.g. IDFYP, ROS2, NLP)"
              className="input-field text-xs py-1.5 flex-1 min-w-[180px]"
            />
            <button
              type="submit"
              disabled={posting || !canActAsAuthor || content.trim().length < 3}
              className="btn-primary text-xs py-2 px-4 disabled:opacity-50"
            >
              <Send className="w-3.5 h-3.5" />
              <span>{posting ? 'Posting…' : 'Post'}</span>
            </button>
          </div>
          {postError && <p className="text-xs text-rose-600">{postError}</p>}
        </form>

        {/* Stream Filter & Sort Controls */}
        <div className="space-y-3">
          <div className="flex flex-wrap items-center gap-1.5">
            <button
              type="button"
              onClick={() => setFilterType('')}
              className={`px-3 py-1.5 rounded-full text-xs font-medium border transition-colors ${
                filterType === ''
                  ? 'bg-slate-900 text-white border-slate-900'
                  : 'bg-white text-slate-600 border-slate-200 hover:bg-slate-50'
              }`}
            >
              All
            </button>
            {PROJECT_TYPES.map((pt) => (
              <button
                key={pt.value}
                type="button"
                onClick={() => setFilterType(pt.value)}
                className={`px-3 py-1.5 rounded-full text-xs font-medium border transition-colors ${
                  filterType === pt.value
                    ? 'bg-slate-900 text-white border-slate-900'
                    : 'bg-white text-slate-600 border-slate-200 hover:bg-slate-50'
                }`}
              >
                {pt.shortLabel}
              </button>
            ))}

            <div className="ml-auto flex items-center gap-1 rounded-full border border-slate-200 bg-white p-0.5">
              <button
                type="button"
                onClick={() => setSort('latest')}
                className={`px-2.5 py-1 rounded-full text-xs font-medium flex items-center gap-1 ${
                  sort === 'latest' ? 'bg-slate-900 text-white' : 'text-slate-600'
                }`}
              >
                <Clock className="w-3 h-3" /> Latest
              </button>
              <button
                type="button"
                onClick={() => setSort('popular')}
                className={`px-2.5 py-1 rounded-full text-xs font-medium flex items-center gap-1 ${
                  sort === 'popular' ? 'bg-slate-900 text-white' : 'text-slate-600'
                }`}
              >
                <Flame className="w-3 h-3" /> Top
              </button>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <div className="flex-1 min-w-[200px]">
              <SearchInput value={search} onChange={setSearch} placeholder="Search feed posts, tags, or authors" />
            </div>
            <select
              value={filterKind}
              onChange={(e) => setFilterKind(e.target.value)}
              aria-label="Filter by post type"
              className="input-field text-xs py-2 w-auto bg-white"
            >
              <option value="">All post types</option>
              {POST_KINDS.map((k) => (
                <option key={k.value} value={k.value}>{k.label}</option>
              ))}
            </select>
          </div>

          {filterTag && (
            <div className="flex items-center gap-2 text-xs text-slate-600">
              <span>Filtered by tag:</span>
              <button
                type="button"
                onClick={() => setFilterTag('')}
                className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-accent-50 text-accent-800 border border-accent-200 font-medium"
              >
                #{filterTag} <X className="w-3 h-3" />
              </button>
            </div>
          )}
        </div>

        {/* Feed Stream */}
        {error && <ErrorMessage message={error} onRetry={() => fetchFeed(0, false)} />}

        {loading ? (
          <LoadingSpinner message="Loading project feed…" />
        ) : posts.length === 0 ? (
          <EmptyState
            title="No posts match yet"
            description="Be the first to share a project pitch, FYP update, or hackathon call."
          />
        ) : (
          <div className="space-y-4">
            {posts.map((post) => {
              const typeMeta = PROJECT_TYPE_MAP[post.project_type || 'GENERAL'] || PROJECT_TYPE_MAP.GENERAL;
              const isExpanded = Boolean(openThreads[post.id]);
              const repliesToShow = threadReplies[post.id] || post.replies_preview || [];
              const canDelete =
                savedProfiles.some((sp) => sp.entityId === post.author_profile_id) ||
                ownsProfile(post.author_profile_id);

              return (
                <article
                  key={post.id}
                  className="bg-white rounded-xl border border-slate-200 p-4 sm:p-5 space-y-3 shadow-xs"
                >
                  {/* Author Header */}
                  <div className="flex items-start justify-between gap-3">
                    <div className="flex items-center gap-3 min-w-0">
                      <div className="w-9 h-9 rounded-full bg-slate-900 text-white flex items-center justify-center font-semibold text-sm shrink-0">
                        {post.author_name[0]?.toUpperCase() || 'G'}
                      </div>
                      <div className="min-w-0">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <Link
                            to={`/profiles/${post.author_profile_id}`}
                            className="font-semibold text-sm text-slate-900 hover:underline truncate"
                          >
                            {post.author_name}
                          </Link>
                          <span className="text-xs text-slate-400">· {timeAgo(post.created_at)}</span>
                        </div>
                        <p className="text-xs text-slate-500 truncate">
                          {post.author_programme}, Year {post.author_year}
                        </p>
                      </div>
                    </div>

                    <div className="flex items-center gap-1.5 shrink-0">
                      <Badge variant={typeMeta.badgeVariant} size="sm">
                        {post.linked_project?.is_idfyp ? 'IDFYP' : typeMeta.shortLabel}
                      </Badge>
                      <Badge variant="default" size="sm">
                        {KIND_LABELS[post.post_kind] || post.post_kind}
                      </Badge>
                      {canDelete && (
                        <button
                          type="button"
                          onClick={() => handleDeletePost(post.id, post.author_profile_id)}
                          className="p-1 text-slate-400 hover:text-rose-600"
                          title="Delete post"
                          aria-label="Delete post"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      )}
                    </div>
                  </div>

                  {/* Body */}
                  <p className="text-[15px] text-slate-800 leading-relaxed whitespace-pre-line">
                    {post.content}
                  </p>

                  {/* Tags */}
                  {post.tags && post.tags.length > 0 && (
                    <div className="flex flex-wrap gap-1.5">
                      {post.tags.map((tg) => (
                        <button
                          key={tg}
                          type="button"
                          onClick={() => setFilterTag(tg)}
                          className="inline-flex items-center gap-0.5 text-xs font-medium text-accent-700 hover:text-accent-900 bg-accent-50/70 px-2 py-0.5 rounded-full"
                        >
                          <Hash className="w-3 h-3" />
                          {tg}
                        </button>
                      ))}
                    </div>
                  )}

                  {/* Quoted Linked Project Card */}
                  {post.linked_project && (
                    <Link
                      to={`/projects/${post.linked_project.id}`}
                      className="block p-3.5 rounded-lg border border-slate-200 bg-slate-50/70 hover:bg-slate-50 transition-colors"
                    >
                      <div className="flex items-start justify-between gap-2">
                        <div className="flex items-center gap-2 min-w-0">
                          <FolderGit2 className="w-4 h-4 text-accent-700 shrink-0" />
                          <span className="font-semibold text-sm text-slate-900 truncate">
                            {post.linked_project.title}
                          </span>
                        </div>
                        <ArrowUpRight className="w-4 h-4 text-slate-400 shrink-0" />
                      </div>
                      <div className="mt-1.5 flex flex-wrap items-center gap-2 text-xs text-slate-600">
                        <span>
                          {post.linked_project.status === 'OPEN'
                            ? `${post.linked_project.additional_members_needed} spot(s) open`
                            : post.linked_project.status}
                        </span>
                        {post.linked_project.required_skills.length > 0 && (
                          <span>· Skills: {post.linked_project.required_skills.join(', ')}</span>
                        )}
                      </div>
                    </Link>
                  )}

                  {/* Action Bar */}
                  <div className="flex items-center gap-5 pt-2 border-t border-slate-100 text-xs text-slate-500">
                    <button
                      type="button"
                      onClick={() => handleToggleLike(post.id)}
                      className={`inline-flex items-center gap-1.5 font-medium transition-colors ${
                        post.liked_by_me ? 'text-rose-600' : 'hover:text-rose-600'
                      }`}
                    >
                      <Heart className={`w-4 h-4 ${post.liked_by_me ? 'fill-rose-600' : ''}`} />
                      <span>{post.likes_count}</span>
                    </button>

                    <button
                      type="button"
                      onClick={() => handleToggleThread(post)}
                      className="inline-flex items-center gap-1.5 font-medium hover:text-accent-700 transition-colors"
                    >
                      <MessageCircle className="w-4 h-4" />
                      <span>
                        {post.replies_count} {post.replies_count === 1 ? 'reply' : 'replies'}
                      </span>
                    </button>
                  </div>

                  {/* Threads-style Reply Thread */}
                  {(isExpanded || repliesToShow.length > 0) && (
                    <div className="mt-2 pl-4 border-l-2 border-slate-200 space-y-3">
                      {repliesToShow.map((rep) => {
                        const canDeleteReply =
                          availableProfiles.some((p) => p.id === rep.author_profile_id) ||
                          ownsProfile(rep.author_profile_id) ||
                          (Boolean(activeAuthorKey) && rep.author_profile_id === authorId.trim());
                        const replyLikes = rep.likes_count ?? 0;
                        return (
                          <div key={rep.id} className="text-sm space-y-1">
                            <div className="flex items-center justify-between gap-2 text-xs">
                              <div className="flex items-center gap-1.5 flex-wrap">
                                <Link
                                  to={`/profiles/${rep.author_profile_id}`}
                                  className="font-semibold text-slate-900 hover:underline"
                                >
                                  {rep.author_name}
                                </Link>
                                <span className="text-slate-400">
                                  · {rep.author_programme} · {timeAgo(rep.created_at)}
                                </span>
                              </div>
                              <div className="flex items-center gap-2 shrink-0">
                                <button
                                  type="button"
                                  onClick={() => handleToggleReplyLike(post.id, rep.id)}
                                  aria-label={rep.liked_by_me ? 'Unlike reply' : 'Like reply'}
                                  className={`inline-flex items-center gap-1 text-xs font-medium transition-colors ${
                                    rep.liked_by_me
                                      ? 'text-rose-600'
                                      : 'text-slate-400 hover:text-rose-600'
                                  }`}
                                >
                                  <Heart
                                    className={`w-3.5 h-3.5 ${
                                      rep.liked_by_me ? 'fill-rose-600' : ''
                                    }`}
                                  />
                                  <span>{replyLikes}</span>
                                </button>
                                {canDeleteReply && (
                                  <button
                                    type="button"
                                    onClick={() =>
                                      handleDeleteReply(post.id, rep.id, rep.author_profile_id)
                                    }
                                    aria-label="Delete reply"
                                    className="text-slate-400 hover:text-rose-600 transition-colors"
                                  >
                                    <Trash2 className="w-3.5 h-3.5" />
                                  </button>
                                )}
                              </div>
                            </div>
                            <p className="text-slate-700 leading-snug">{rep.content}</p>
                          </div>
                        );
                      })}

                      {!isExpanded && post.replies_count > repliesToShow.length && (
                        <button
                          type="button"
                          onClick={() => handleToggleThread(post)}
                          className="text-xs font-medium text-accent-700 hover:underline"
                        >
                          View all {post.replies_count} replies
                        </button>
                      )}

                      {isExpanded &&
                        (canActAsAuthor ? (
                          <form
                            onSubmit={(e) => handleSendReply(e, post.id)}
                            className="flex items-center gap-2 pt-1"
                          >
                            <input
                              type="text"
                              value={replyText[post.id] || ''}
                              onChange={(e) =>
                                setReplyText((prev) => ({
                                  ...prev,
                                  [post.id]: e.target.value,
                                }))
                              }
                              placeholder="Write a reply…"
                              className="input-field text-xs py-1.5 flex-1"
                            />
                            <button
                              type="submit"
                              disabled={
                                replySubmitting[post.id] ||
                                !(replyText[post.id] || '').trim()
                              }
                              className="btn-primary text-xs py-1.5 px-3 disabled:opacity-50"
                            >
                              Reply
                            </button>
                          </form>
                        ) : (
                          <div className="flex flex-wrap items-center gap-2 pt-1 text-xs text-slate-500">
                            <span>Want to join this thread?</span>
                            <Link
                              to="/login"
                              className="font-medium text-accent-700 hover:underline"
                            >
                              Log in
                            </Link>
                            <span>or</span>
                            <Link
                              to="/profiles/new"
                              className="font-medium text-accent-700 hover:underline"
                            >
                              create a profile
                            </Link>
                          </div>
                        ))}
                    </div>
                  )}
                </article>
              );
            })}

            {posts.length < total && (
              <div className="flex justify-center pt-2">
                <button
                  type="button"
                  onClick={() => fetchFeed(posts.length, true)}
                  disabled={loadingMore}
                  className="btn-secondary text-sm py-2 px-5"
                >
                  {loadingMore ? 'Loading more…' : `Load more (${total - posts.length} remaining)`}
                </button>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};

export default FeedPage;
