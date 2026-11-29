import React, { useState, useEffect, useRef } from 'react';
import { Link } from 'react-router-dom';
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
import Badge from '../components/ui/Badge';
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

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    sendQuestion(input);
  };

  return (
    <div className="space-y-6 max-w-5xl mx-auto pb-8">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 border-b border-slate-200/80 pb-5">
        <div>
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-400">
            <Sparkles className="w-3.5 h-3.5 text-sky-600" />
            <span>Multi-Agent Grounded Assistant</span>
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 mt-1">
            GIKI AI Academic Assistant
          </h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Orchestrator routes queries to Academic & Research agents and separates verified records from missing or uncertain data.
          </p>
        </div>

        <div className="flex items-center gap-2 flex-wrap">
          {statusInfo?.llm?.active_provider && (
            <span className="text-[11px] font-medium px-2.5 py-1 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 flex items-center gap-1.5">
              <Cpu className="w-3.5 h-3.5" />
              <span>
                {statusInfo.llm.active_provider.toUpperCase()} ({statusInfo.llm.active_provider === 'gemini' ? statusInfo.llm.gemini_model : statusInfo.llm.groq_synthesis_model})
              </span>
            </span>
          )}
          {messages.length > 0 && (
            <button
              onClick={() => setMessages([])}
              className="btn-secondary text-xs py-1.5 px-3 text-slate-600"
            >
              <Trash2 className="w-3.5 h-3.5" />
              <span>Clear Chat</span>
            </button>
          )}
        </div>
      </div>

      {/* Architecture Flow Banner */}
      <div className="card p-4 bg-slate-50/80 border-slate-200 flex flex-wrap items-center justify-between gap-3 text-xs text-slate-600">
        <div className="flex flex-wrap items-center gap-2 font-medium">
          <span className="px-2 py-0.5 rounded bg-white border border-slate-200 text-slate-800">Student Question</span>
          <ArrowRight className="w-3.5 h-3.5 text-slate-400" />
          <span className="px-2 py-0.5 rounded bg-sky-50 border border-sky-200 text-sky-800">Orchestrator</span>
          <ArrowRight className="w-3.5 h-3.5 text-slate-400" />
          <span className="px-2 py-0.5 rounded bg-teal-50 border border-teal-200 text-teal-800">Academic / Research Agents</span>
          <ArrowRight className="w-3.5 h-3.5 text-slate-400" />
          <span className="px-2 py-0.5 rounded bg-emerald-50 border border-emerald-200 text-emerald-800">Grounded Response</span>
        </div>
        <span className="text-[11px] text-slate-400">Zero-Invention Policy Enforced</span>
      </div>

      {/* Starter Questions when empty */}
      {messages.length === 0 && (
        <div className="card p-6 bg-white space-y-4">
          <h2 className="text-sm font-bold text-slate-900">Try asking about GIKI courses, faculty, research, or CourseHub resources:</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
            {STARTER_QUESTIONS.map((q) => (
              <button
                key={q}
                type="button"
                onClick={() => sendQuestion(q)}
                className="p-3.5 rounded-xl border border-slate-200 hover:border-sky-300 hover:bg-sky-50/40 text-left text-xs text-slate-700 transition-all flex items-start justify-between gap-2 group"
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
              <div className="max-w-2xl px-4 py-3 rounded-2xl bg-slate-900 text-white text-sm shadow-xs">
                {msg.content}
              </div>
            ) : (
              <div className="w-full card p-5 sm:p-6 bg-white space-y-4">
                {/* Trace & Mode Metadata */}
                {msg.meta && (
                  <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-slate-100">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <Badge variant="sky" size="sm">
                        Type: {msg.meta.question_type.toUpperCase()}
                      </Badge>
                      {msg.meta.agents_used.map((ag) => (
                        <Badge key={ag} variant="teal" size="sm">
                          {ag}
                        </Badge>
                      ))}
                    </div>
                    <span className="text-[11px] font-mono text-slate-400">
                      {msg.meta.llm_info.provider} • {msg.meta.llm_info.model}
                    </span>
                  </div>
                )}

                {/* Grounded Synthesized Answer */}
                <div className="text-sm text-slate-700 leading-relaxed whitespace-pre-line">
                  {msg.content}
                </div>

                {/* CourseHub Direct Links */}
                {msg.meta && msg.meta.coursehub_links.length > 0 && (
                  <div className="p-4 rounded-xl bg-sky-50/60 border border-sky-200/80 space-y-2.5">
                    <div className="text-xs font-bold text-sky-900 flex items-center gap-1.5">
                      <ExternalLink className="w-3.5 h-3.5 text-sky-600" />
                      <span>Direct CourseHub Resource Links</span>
                    </div>
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                      {msg.meta.coursehub_links.map((ch) => (
                        <a
                          key={ch.id}
                          href={ch.coursehub_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="p-2.5 rounded-lg bg-white border border-sky-200 hover:border-sky-400 transition-all flex items-center justify-between gap-2 group"
                        >
                          <div className="min-w-0">
                            <div className="text-xs font-bold text-slate-900 group-hover:text-sky-700 truncate">
                              {ch.code}{ch.alt_code ? ` (${ch.alt_code})` : ''}: {ch.name}
                            </div>
                            <div className="text-[10px] text-slate-400 truncate">
                              {ch.program_name}
                            </div>
                          </div>
                          <ExternalLink className="w-3.5 h-3.5 text-sky-600 flex-shrink-0" />
                        </a>
                      ))}
                    </div>
                  </div>
                )}

                {/* Verified vs Missing/Uncertain Side-by-Side Breakdown */}
                {msg.meta && (msg.meta.verified_facts.length > 0 || msg.meta.missing_or_uncertain.length > 0) && (
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3 pt-2">
                    <div className="p-3.5 rounded-xl bg-emerald-50/70 border border-emerald-200/80 space-y-1.5">
                      <div className="flex items-center gap-1.5 text-xs font-bold text-emerald-900">
                        <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
                        <span>Verified Records ({msg.meta.verified_facts.length})</span>
                      </div>
                      <ul className="space-y-1 text-[11px] text-emerald-900/90 list-disc pl-4">
                        {msg.meta.verified_facts.slice(0, 5).map((f, idx) => (
                          <li key={idx}>{f}</li>
                        ))}
                      </ul>
                    </div>

                    <div className="p-3.5 rounded-xl bg-amber-50/70 border border-amber-200/80 space-y-1.5">
                      <div className="flex items-center gap-1.5 text-xs font-bold text-amber-900">
                        <AlertTriangle className="w-3.5 h-3.5 text-amber-600" />
                        <span>Missing / Uncertain ({msg.meta.missing_or_uncertain.length})</span>
                      </div>
                      {msg.meta.missing_or_uncertain.length > 0 ? (
                        <ul className="space-y-1 text-[11px] text-amber-900/90 list-disc pl-4">
                          {msg.meta.missing_or_uncertain.slice(0, 5).map((m, idx) => (
                            <li key={idx}>{m}</li>
                          ))}
                        </ul>
                      ) : (
                        <p className="text-[11px] text-amber-800/80">
                          No missing fields or unresolved flags in the retrieved records.
                        </p>
                      )}
                    </div>
                  </div>
                )}

                {/* Internal GIKI Nexus Citations */}
                {msg.meta && msg.meta.citations.length > 0 && (
                  <div className="flex flex-wrap items-center gap-1.5 pt-2 border-t border-slate-100">
                    <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400 mr-1">
                      Explore in GIKI Nexus:
                    </span>
                    {msg.meta.citations.map((cit) => (
                      <Link
                        key={`${cit.entity_type}_${cit.id}`}
                        to={cit.internal_path}
                        className="px-2 py-0.5 rounded-md text-[11px] font-medium bg-slate-100 hover:bg-slate-200 text-slate-700 inline-flex items-center gap-1 transition-colors"
                      >
                        {cit.entity_type === 'faculty' ? (
                          <Users className="w-3 h-3 text-teal-600" />
                        ) : (
                          <BookOpen className="w-3 h-3 text-sky-600" />
                        )}
                        <span>{cit.label}</span>
                      </Link>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
        ))}

        {loading && (
          <div className="card p-5 bg-white">
            <LoadingSpinner size="sm" message="Orchestrator is routing to Academic & Research agents..." />
          </div>
        )}

        {error && (
          <div className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-700">
            {error}
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Input Bar */}
      <form onSubmit={handleSubmit} className="sticky bottom-4">
        <div className="flex items-center gap-2 p-2 rounded-2xl bg-white border border-slate-300 shadow-lg focus-within:ring-2 focus-within:ring-sky-500">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask about courses, prerequisites, faculty research, publications, or CourseHub links..."
            className="flex-1 px-3 py-2 text-sm bg-transparent border-0 focus:outline-none placeholder:text-slate-400"
          />
          <button
            type="submit"
            disabled={loading || !input.trim()}
            className="btn-primary text-xs py-2.5 px-4 rounded-xl disabled:opacity-50 flex items-center gap-1.5"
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
