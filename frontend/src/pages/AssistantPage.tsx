import React, { useState, useEffect, useRef } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { PageHeader } from '../components/ui/Page';
import {
  Sparkles,
  Send,
  CheckCircle2,
  AlertTriangle,
  ExternalLink,
  BookOpen,
  Users,
  Cpu,
  ArrowRight,
  Trash2,
} from 'lucide-react';
import { askAssistant, getAssistantStatus, AssistantResponse } from '../services/api';
import Markdown from '../components/ui/Markdown';
import LoadingSpinner from '../components/ui/LoadingSpinner';

interface MessageItem {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  meta?: AssistantResponse;
}

const STARTER_QUESTIONS = [
  'I want to study NLP — what courses exist at GIKI and where can I access CourseHub resources?',
  'Which faculty members research Machine Learning or Computer Vision?',
  'What are the prerequisites for AI331 and are any missing from the catalog?',
  'Who teaches CS101 or AI351 this semester?',
];

export const AssistantPage: React.FC = () => {
  const [messages, setMessages] = useState<MessageItem[]>([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [statusInfo, setStatusInfo] = useState<any>(null);
  const bottomRef = useRef<HTMLDivElement | null>(null);
  const [params, setParams] = useSearchParams();
  const askedFromLink = useRef(false);

  useEffect(() => {
    getAssistantStatus()
      .then(setStatusInfo)
      .catch(() => null);
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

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
      const resp = await askAssistant(clean, nextHistory);
      const botMsg: MessageItem = {
        id: `a_${Date.now()}`,
        role: 'assistant',
        content: resp.answer,
        meta: resp,
      };
      setMessages((prev) => [...prev, botMsg]);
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

  return (
    <div className="space-y-6 max-w-4xl pb-8">
      <PageHeader
        title="Ask the assistant"
        description="Ask about GIKI courses, prerequisites, faculty research, or topics to study — get organized GIKI Nexus details alongside popular online courses and YouTube resources."
        actions={
          messages.length > 0 ? (
            <button onClick={() => setMessages([])} className="btn-secondary">
              <Trash2 className="w-4 h-4" />
              <span>New conversation</span>
            </button>
          ) : undefined
        }
      />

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
              <div className="max-w-2xl px-4 py-2.5 rounded-lg bg-accent-700 text-white">
                {msg.content}
              </div>
            ) : (
              <div className="w-full panel">
                <Markdown text={msg.content} />

                {msg.meta && msg.meta.citations.length > 0 && (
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

                {msg.meta && (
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

      {/* Input Bar */}
      <form onSubmit={handleSubmit} className="sticky bottom-4">
        <div className="flex items-center gap-2 p-2 rounded-lg bg-white border border-slate-300 shadow-md focus-within:ring-2 focus-within:ring-accent-500">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask a question"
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
  );
};

export default AssistantPage;
