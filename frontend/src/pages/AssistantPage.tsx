import React, { useState, useEffect, useMemo, useRef } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import {
  Send,
  ArrowRight,
  Trash2,
  Plus,
  MessageSquare,
  PanelLeftClose,
  PanelLeftOpen,
  Pencil,
  Check,
  X,
  Search,
  Lock,
} from 'lucide-react';
import {
  askAssistant,
  getAssistantStatus,
  getAssistantConversations,
  getAssistantConversation,
  renameAssistantConversation,
  deleteAssistantConversation,
  AssistantResponse,
  AssistantConversationSummary,
} from '../services/api';
import { useAuth } from '../context/AuthContext';
import Markdown from '../components/ui/Markdown';
import LoadingSpinner from '../components/ui/LoadingSpinner';

interface MessageItem {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  meta?: Partial<AssistantResponse> | null;
}

const STARTER_QUESTIONS = [
  'I want to study NLP — what courses exist at GIKI and where can I access CourseHub resources?',
  'Which faculty members research Machine Learning or Computer Vision?',
  'What are the prerequisites for AI331 and are any missing from the catalog?',
  'Who teaches CS101 or AI351 this semester?',
];

function recencyBucket(iso: string): 'Today' | 'Yesterday' | 'Previous 7 days' | 'Older' {
  const dt = new Date(iso);
  const now = new Date();
  const startToday = new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime();
  const startDay = new Date(dt.getFullYear(), dt.getMonth(), dt.getDate()).getTime();
  const diffDays = Math.round((startToday - startDay) / 86_400_000);
  if (diffDays <= 0) return 'Today';
  if (diffDays === 1) return 'Yesterday';
  if (diffDays <= 7) return 'Previous 7 days';
  return 'Older';
}

export const AssistantPage: React.FC = () => {
  const { user, config } = useAuth();
  const authLoading = config === null;
  const [params, setParams] = useSearchParams();

  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [conversations, setConversations] = useState<AssistantConversationSummary[]>([]);
  const [convsLoading, setConvsLoading] = useState(false);
  const [chatFilter, setChatFilter] = useState('');

  const [activeChatId, setActiveChatId] = useState<string | null>(() => params.get('chat'));
  const [activeChatTitle, setActiveChatTitle] = useState<string>('New chat');
  const [loadingChat, setLoadingChat] = useState(false);

  const [editingChatId, setEditingChatId] = useState<string | null>(null);
  const [editingTitle, setEditingTitle] = useState('');

  const [messages, setMessages] = useState<MessageItem[]>([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [statusInfo, setStatusInfo] = useState<any>(null);

  const bottomRef = useRef<HTMLDivElement | null>(null);
  const askedFromLink = useRef(false);

  useEffect(() => {
    getAssistantStatus()
      .then(setStatusInfo)
      .catch(() => null);
  }, []);

  const refreshConversations = async () => {
    if (!user) {
      setConversations([]);
      return;
    }
    setConvsLoading(true);
    try {
      const list = await getAssistantConversations();
      setConversations(list);
    } catch {
      // ignore background list error
    } finally {
      setConvsLoading(false);
    }
  };

  useEffect(() => {
    if (authLoading) return;
    if (!user) {
      setConversations([]);
      if (activeChatId) {
        setActiveChatId(null);
        setActiveChatTitle('New chat');
        setMessages([]);
      }
      return;
    }
    refreshConversations();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user?.email, authLoading]);

  const openConversation = async (chatId: string) => {
    if (!user) return;
    setLoadingChat(true);
    setError(null);
    try {
      const detail = await getAssistantConversation(chatId);
      setActiveChatId(detail.id);
      setActiveChatTitle(detail.title);
      setMessages(
        detail.messages.map((m) => ({
          id: m.id,
          role: m.role,
          content: m.content,
          meta: m.meta || undefined,
        }))
      );
      setParams({ chat: detail.id }, { replace: true });
    } catch (err: any) {
      setError(err.message || 'Could not load conversation');
      setActiveChatId(null);
      setParams({}, { replace: true });
    } finally {
      setLoadingChat(false);
    }
  };

  useEffect(() => {
    if (!authLoading && user && activeChatId && messages.length === 0) {
      openConversation(activeChatId);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [authLoading, user?.email]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  const startNewChat = () => {
    setActiveChatId(null);
    setActiveChatTitle('New chat');
    setMessages([]);
    setError(null);
    setParams({}, { replace: true });
  };

  const sendQuestion = async (qText: string) => {
    const clean = qText.trim();
    if (!clean || loading) return;

    const userMsg: MessageItem = {
      id: `u_${Date.now()}`,
      role: 'user',
      content: clean,
    };
    const nextHistory = messages.map((m) => ({ role: m.role, content: m.content }));
    setMessages((prev) => [...prev, userMsg]);
    setInput('');
    setLoading(true);
    setError(null);

    try {
      const resp = await askAssistant(clean, nextHistory, activeChatId);
      const botMsg: MessageItem = {
        id: `a_${Date.now()}`,
        role: 'assistant',
        content: resp.answer,
        meta: resp,
      };
      setMessages((prev) => [...prev, botMsg]);

      if (resp.conversation_id) {
        setActiveChatId(resp.conversation_id);
        if (resp.conversation_title) setActiveChatTitle(resp.conversation_title);
        setParams({ chat: resp.conversation_id }, { replace: true });
        await refreshConversations();
      }
    } catch (err: any) {
      setError(err.message || 'Assistant request failed');
    } finally {
      setLoading(false);
    }
  };

  // Links like /assistant?q=... ask that question once on arrival
  useEffect(() => {
    const q = params.get('q');
    if (q && !askedFromLink.current) {
      askedFromLink.current = true;
      setParams({}, { replace: true });
      sendQuestion(q);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    sendQuestion(input);
  };

  const handleRenameSubmit = async (chatId: string) => {
    const next = editingTitle.trim();
    if (!next) {
      setEditingChatId(null);
      return;
    }
    try {
      const updated = await renameAssistantConversation(chatId, next);
      setConversations((prev) =>
        prev.map((c) => (c.id === chatId ? { ...c, title: updated.title } : c))
      );
      if (activeChatId === chatId) setActiveChatTitle(updated.title);
    } catch (err: any) {
      setError(err.message || 'Could not rename chat');
    } finally {
      setEditingChatId(null);
    }
  };

  const handleDeleteChat = async (chatId: string, e: React.MouseEvent) => {
    e.stopPropagation();
    if (!window.confirm('Delete this conversation?')) return;
    try {
      await deleteAssistantConversation(chatId);
      setConversations((prev) => prev.filter((c) => c.id !== chatId));
      if (activeChatId === chatId) {
        startNewChat();
      }
    } catch (err: any) {
      setError(err.message || 'Could not delete chat');
    }
  };

  const groupedConversations = useMemo(() => {
    const filterLow = chatFilter.trim().toLowerCase();
    const filtered = filterLow
      ? conversations.filter(
          (c) =>
            c.title.toLowerCase().includes(filterLow) ||
            (c.preview || '').toLowerCase().includes(filterLow)
        )
      : conversations;

    const groups: { label: string; items: AssistantConversationSummary[] }[] = [
      { label: 'Today', items: [] },
      { label: 'Yesterday', items: [] },
      { label: 'Previous 7 days', items: [] },
      { label: 'Older', items: [] },
    ];
    for (const c of filtered) {
      const bucket = recencyBucket(c.updated_at || c.created_at);
      const target = groups.find((g) => g.label === bucket) || groups[3];
      target.items.push(c);
    }
    return groups.filter((g) => g.items.length > 0);
  }, [conversations, chatFilter]);

  return (
    <div className="max-w-6xl mx-auto pb-8">
      <div className="flex flex-col lg:flex-row gap-5 items-start">
        {/* Gemini / ChatGPT-style Conversation Sidebar */}
        {sidebarOpen && (
          <aside className="w-full lg:w-72 shrink-0 rounded-xl border border-slate-200 bg-white shadow-sm overflow-hidden flex flex-col lg:sticky lg:top-20 lg:max-h-[calc(100vh-7rem)]">
            <div className="p-3 border-b border-slate-100 flex items-center justify-between gap-2 bg-surface-50">
              <button
                type="button"
                onClick={startNewChat}
                className="btn-primary text-xs py-2 px-3 flex-1 justify-center"
              >
                <Plus className="w-3.5 h-3.5" />
                <span>New chat</span>
              </button>
              <button
                type="button"
                onClick={() => setSidebarOpen(false)}
                title="Hide chat sidebar"
                aria-label="Hide chat sidebar"
                className="p-2 rounded-lg text-slate-500 hover:bg-slate-100 hover:text-slate-800 transition-colors"
              >
                <PanelLeftClose className="w-4 h-4" />
              </button>
            </div>

            {user ? (
              <>
                {conversations.length > 4 && (
                  <div className="p-2.5 border-b border-slate-100">
                    <div className="relative">
                      <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-1/2 -translate-y-1/2" />
                      <input
                        type="text"
                        value={chatFilter}
                        onChange={(e) => setChatFilter(e.target.value)}
                        placeholder="Search your chats…"
                        className="input-field text-xs py-1.5 pl-8 pr-2.5"
                      />
                    </div>
                  </div>
                )}

                <div className="flex-1 overflow-y-auto p-2 space-y-4 min-h-[180px] max-h-[55vh] lg:max-h-none">
                  {convsLoading && conversations.length === 0 ? (
                    <LoadingSpinner size="sm" message="Loading history…" className="py-6" />
                  ) : groupedConversations.length === 0 ? (
                    <div className="px-2 py-6 text-center text-xs text-slate-500">
                      {chatFilter.trim()
                        ? 'No matching conversations.'
                        : 'Your saved chats will appear here automatically once you ask a question.'}
                    </div>
                  ) : (
                    groupedConversations.map((grp) => (
                      <div key={grp.label} className="space-y-1">
                        <p className="px-2 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                          {grp.label}
                        </p>
                        <ul className="space-y-0.5">
                          {grp.items.map((c) => {
                            const isActive = c.id === activeChatId;
                            const isEditing = editingChatId === c.id;
                            return (
                              <li key={c.id}>
                                <div
                                  onClick={() => {
                                    if (!isEditing) openConversation(c.id);
                                  }}
                                  className={`group flex items-center gap-2 px-2.5 py-2 rounded-lg text-xs cursor-pointer transition-colors ${
                                    isActive
                                      ? 'bg-accent-50 text-accent-900 font-medium border border-accent-200/70'
                                      : 'text-slate-700 hover:bg-slate-100'
                                  }`}
                                >
                                  <MessageSquare
                                    className={`w-3.5 h-3.5 shrink-0 ${
                                      isActive ? 'text-accent-700' : 'text-slate-400'
                                    }`}
                                  />

                                  {isEditing ? (
                                    <div
                                      className="flex-1 flex items-center gap-1 min-w-0"
                                      onClick={(e) => e.stopPropagation()}
                                    >
                                      <input
                                        type="text"
                                        autoFocus
                                        value={editingTitle}
                                        onChange={(e) => setEditingTitle(e.target.value)}
                                        onKeyDown={(e) => {
                                          if (e.key === 'Enter') handleRenameSubmit(c.id);
                                          if (e.key === 'Escape') setEditingChatId(null);
                                        }}
                                        className="input-field text-xs py-0.5 px-1.5 flex-1 min-w-0 bg-white"
                                      />
                                      <button
                                        type="button"
                                        onClick={() => handleRenameSubmit(c.id)}
                                        aria-label="Save title"
                                        className="p-0.5 text-emerald-700 hover:text-emerald-900"
                                      >
                                        <Check className="w-3.5 h-3.5" />
                                      </button>
                                      <button
                                        type="button"
                                        onClick={() => setEditingChatId(null)}
                                        aria-label="Cancel rename"
                                        className="p-0.5 text-slate-400 hover:text-slate-700"
                                      >
                                        <X className="w-3.5 h-3.5" />
                                      </button>
                                    </div>
                                  ) : (
                                    <>
                                      <span className="flex-1 truncate" title={c.title}>
                                        {c.title}
                                      </span>
                                      <div
                                        className={`flex items-center gap-0.5 shrink-0 ${
                                          isActive
                                            ? 'opacity-100'
                                            : 'opacity-0 group-hover:opacity-100'
                                        } transition-opacity`}
                                      >
                                        <button
                                          type="button"
                                          onClick={(e) => {
                                            e.stopPropagation();
                                            setEditingChatId(c.id);
                                            setEditingTitle(c.title);
                                          }}
                                          aria-label="Rename chat"
                                          title="Rename chat"
                                          className="p-1 text-slate-400 hover:text-slate-700 rounded"
                                        >
                                          <Pencil className="w-3 h-3" />
                                        </button>
                                        <button
                                          type="button"
                                          onClick={(e) => handleDeleteChat(c.id, e)}
                                          aria-label="Delete chat"
                                          title="Delete chat"
                                          className="p-1 text-slate-400 hover:text-rose-600 rounded"
                                        >
                                          <Trash2 className="w-3 h-3" />
                                        </button>
                                      </div>
                                    </>
                                  )}
                                </div>
                              </li>
                            );
                          })}
                        </ul>
                      </div>
                    ))
                  )}
                </div>

                <div className="px-3 py-2 border-t border-slate-100 bg-surface-50 text-[11px] text-slate-500 flex items-center justify-between gap-2">
                  <span className="truncate">Saved to {user.email}</span>
                  <span className="shrink-0 font-medium text-slate-600">
                    {conversations.length} {conversations.length === 1 ? 'chat' : 'chats'}
                  </span>
                </div>
              </>
            ) : (
              <div className="p-4 space-y-3 text-xs text-slate-600">
                <div className="flex items-start gap-2">
                  <Lock className="w-4 h-4 text-accent-700 shrink-0 mt-0.5" />
                  <div>
                    <p className="font-semibold text-slate-900">Save your chat history</p>
                    <p className="mt-1 leading-relaxed">
                      Log in or sign up to keep every assistant conversation synced to your account.
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <Link to="/login" className="btn-secondary text-xs py-1.5 px-3 flex-1 justify-center">
                    Log in
                  </Link>
                  <Link to="/signup" className="btn-primary text-xs py-1.5 px-3 flex-1 justify-center">
                    Sign up
                  </Link>
                </div>
              </div>
            )}
          </aside>
        )}

        {/* Main Chat Workspace */}
        <div className="flex-1 min-w-0 w-full space-y-5">
          {/* Top Bar */}
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 pb-4">
            <div className="flex items-center gap-2.5 min-w-0">
              {!sidebarOpen && (
                <button
                  type="button"
                  onClick={() => setSidebarOpen(true)}
                  title="Show chat sidebar"
                  aria-label="Show chat sidebar"
                  className="p-2 rounded-lg border border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
                >
                  <PanelLeftOpen className="w-4 h-4" />
                </button>
              )}
              <div className="min-w-0">
                <h1 className="font-display text-2xl sm:text-3xl font-semibold text-slate-900 truncate">
                  {activeChatId ? activeChatTitle : 'Ask the assistant'}
                </h1>
                <p className="text-xs sm:text-sm text-slate-500 mt-0.5">
                  Ask about GIKI courses, prerequisites, instructors, or faculty research.
                  {statusInfo?.active_provider && statusInfo.active_provider !== 'offline_deterministic'
                    ? ` Powered by ${statusInfo.active_provider === 'gemini' ? 'Gemini' : statusInfo.active_provider}.`
                    : ''}
                </p>
              </div>
            </div>

            {messages.length > 0 && (
              <button onClick={startNewChat} className="btn-secondary text-xs py-1.5 px-3 shrink-0">
                <Plus className="w-3.5 h-3.5" />
                <span>New chat</span>
              </button>
            )}
          </div>

          {loadingChat ? (
            <div className="panel py-12">
              <LoadingSpinner size="md" message="Loading conversation…" />
            </div>
          ) : (
            <>
              {/* Starter Questions when empty */}
              {messages.length === 0 && (
                <div className="space-y-3">
                  <h2 className="eyebrow">Try asking</h2>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                    {STARTER_QUESTIONS.map((q) => (
                      <button
                        key={q}
                        type="button"
                        onClick={() => sendQuestion(q)}
                        className="card-hover p-3.5 text-left text-sm text-slate-700 flex items-start justify-between gap-2 group"
                      >
                        <span className="leading-relaxed">{q}</span>
                        <ArrowRight className="w-3.5 h-3.5 text-slate-400 group-hover:text-sky-600 flex-shrink-0 mt-0.5" />
                      </button>
                    ))}
                  </div>
                </div>
              )}

              {/* Conversation Thread */}
              <div className="space-y-5">
                {messages.map((msg) => (
                  <div
                    key={msg.id}
                    className={msg.role === 'user' ? 'flex justify-end' : 'flex justify-start'}
                  >
                    {msg.role === 'user' ? (
                      <div className="max-w-2xl px-4 py-2.5 rounded-lg bg-accent-700 text-white text-sm">
                        {msg.content}
                      </div>
                    ) : (
                      <div className="w-full panel">
                        <Markdown text={msg.content} />

                        {msg.meta?.citations && msg.meta.citations.length > 0 && (
                          <p className="mt-5 pt-4 border-t border-slate-100 text-sm text-slate-600">
                            <span className="text-slate-500">In GIKI Nexus: </span>
                            {msg.meta.citations.map((cit, i) => (
                              <React.Fragment key={`${cit.entity_type}_${cit.id}`}>
                                {i > 0 && ' · '}
                                <Link to={cit.internal_path} className="link">
                                  {cit.label.replace(/\s*\((Verified|Unverified)\)$/, '')}
                                </Link>
                              </React.Fragment>
                            ))}
                          </p>
                        )}

                        {msg.meta?.llm_info && (
                          <p className="mt-3 text-xs text-slate-400">
                            {msg.meta.llm_info.mode === 'deterministic_fallback'
                              ? 'Answered directly from GIKI Nexus data.'
                              : `Written by ${msg.meta.llm_info.provider === 'gemini' ? 'Gemini' : 'Groq'} from GIKI Nexus data.`}
                          </p>
                        )}
                      </div>
                    )}
                  </div>
                ))}

                {loading && (
                  <div className="panel">
                    <LoadingSpinner size="sm" message="Looking that up…" className="py-2 justify-start" />
                  </div>
                )}

                {error && (
                  <div className="p-3 rounded-lg bg-rose-50 border border-rose-200 text-sm text-rose-700">
                    {error}
                  </div>
                )}
                <div ref={bottomRef} />
              </div>
            </>
          )}

          {/* Input Bar */}
          <form onSubmit={handleSubmit} className="sticky bottom-4">
            <div className="flex items-center gap-2 p-2 rounded-lg bg-white border border-slate-300 shadow-md focus-within:ring-2 focus-within:ring-accent-500">
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder={
                  user
                    ? 'Ask a question (saved automatically to your chat history)…'
                    : 'Ask a question…'
                }
                className="flex-1 px-3 py-2 text-sm bg-transparent border-0 focus:outline-none placeholder:text-slate-400"
              />
              <button
                type="submit"
                disabled={loading || !input.trim()}
                className="btn-primary"
              >
                <Send className="w-3.5 h-3.5" />
                <span>Ask</span>
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
};

export default AssistantPage;
