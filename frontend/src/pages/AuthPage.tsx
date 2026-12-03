import React, { useState } from 'react';
import { Link, useLocation, useNavigate, useSearchParams } from 'react-router-dom';
import {
  AlertCircle,
  ArrowRight,
  Bookmark,
  CheckCircle2,
  Eye,
  EyeOff,
  KeyRound,
  Lock,
  LogOut,
  Mail,
  ShieldCheck,
  Sparkles,
  User,
  UserPlus,
  Users,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { changePassword, forgotPassword, resetPassword } from '../services/api';
import { PageHeader } from '../components/ui/Page';
import type { AuthMe } from '../types';

function safeNextPath(raw: string | null): string | null {
  if (!raw || !raw.startsWith('/') || raw.startsWith('//')) return null;
  return raw;
}

type AuthMode = 'login' | 'signup' | 'forgot';

export const AuthPage: React.FC = () => {
  const { user, login, register, signOut } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [params] = useSearchParams();

  const initialMode: AuthMode =
    location.pathname === '/signup' || params.get('mode') === 'signup'
      ? 'signup'
      : params.get('mode') === 'forgot'
      ? 'forgot'
      : 'login';

  const [mode, setMode] = useState<AuthMode>(initialMode);
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);

  // Forgot / Reset password state
  const [resetRequested, setResetRequested] = useState(false);
  const [resetCode, setResetCode] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmNewPassword, setConfirmNewPassword] = useState('');
  const [devResetCode, setDevResetCode] = useState<string | null>(null);

  // Change password (when signed in)
  const [showChangePw, setShowChangePw] = useState(false);
  const [curPw, setCurPw] = useState('');
  const [chgNewPw, setChgNewPw] = useState('');
  const [chgConfirmPw, setChgConfirmPw] = useState('');

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const nextPath = safeNextPath(params.get('next'));

  const handleSuccess = (me: AuthMe | null) => {
    setError(null);
    if (me && me.profiles.length === 0) {
      navigate('/profiles/new?welcome=1', { replace: true });
      return;
    }
    navigate(nextPath || '/my-space', { replace: true });
  };

  const switchMode = (next: AuthMode) => {
    setMode(next);
    setError(null);
    setNotice(null);
    if (next !== 'forgot') {
      setResetRequested(false);
      setDevResetCode(null);
    }
  };

  const handleLoginSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    setNotice(null);
    try {
      const me = await login(email.trim(), password);
      handleSuccess(me);
    } catch (err: any) {
      setError(err.message || 'Invalid email or password.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleSignupSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setNotice(null);
    if (password.length < 8) {
      setError('Password must be at least 8 characters long.');
      return;
    }
    if (password !== confirmPassword) {
      setError('Passwords do not match.');
      return;
    }
    setSubmitting(true);
    try {
      const me = await register(name.trim(), email.trim(), password);
      handleSuccess(me);
    } catch (err: any) {
      setError(err.message || 'Could not create account.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleRequestReset = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    setNotice(null);
    setDevResetCode(null);
    try {
      const res = await forgotPassword(email.trim());
      setResetRequested(true);
      setNotice(res.message);
      if (res.dev_reset_code) {
        setDevResetCode(res.dev_reset_code);
        setResetCode(res.dev_reset_code);
      }
    } catch (err: any) {
      setError(err.message || 'Could not start password reset.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleResetPasswordSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setNotice(null);
    if (newPassword.length < 8) {
      setError('New password must be at least 8 characters long.');
      return;
    }
    if (newPassword !== confirmNewPassword) {
      setError('New passwords do not match.');
      return;
    }
    setSubmitting(true);
    try {
      const res = await resetPassword({
        email: email.trim(),
        reset_code: resetCode.trim(),
        new_password: newPassword,
      });
      setMode('login');
      setPassword('');
      setResetCode('');
      setNewPassword('');
      setConfirmNewPassword('');
      setResetRequested(false);
      setDevResetCode(null);
      setNotice(res.message || 'Password updated. You can now log in.');
    } catch (err: any) {
      setError(err.message || 'Password reset failed.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setNotice(null);
    if (chgNewPw.length < 8) {
      setError('New password must be at least 8 characters long.');
      return;
    }
    if (chgNewPw !== chgConfirmPw) {
      setError('New passwords do not match.');
      return;
    }
    setSubmitting(true);
    try {
      const res = await changePassword({ current_password: curPw, new_password: chgNewPw });
      setCurPw('');
      setChgNewPw('');
      setChgConfirmPw('');
      setShowChangePw(false);
      setNotice(res.message);
    } catch (err: any) {
      setError(err.message || 'Failed to change password.');
    } finally {
      setSubmitting(false);
    }
  };

  if (user) {
    const initials = user.name
      .split(/\s+/)
      .map((w) => w[0])
      .slice(0, 2)
      .join('')
      .toUpperCase();

    return (
      <div className="max-w-3xl mx-auto space-y-6">
        <PageHeader
          eyebrow="GIKI Nexus Account"
          title="You’re signed in"
          description="Your account is active in this browser. Linked student profiles and projects stay authorized automatically."
        />

        <div className="card p-6 sm:p-7 space-y-6">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-5 border-b border-slate-100">
            <div className="flex items-center gap-3.5 min-w-0">
              <div className="w-12 h-12 rounded-full bg-accent-100 text-accent-800 grid place-items-center font-display font-semibold text-lg shrink-0">
                {initials || 'U'}
              </div>
              <div className="min-w-0">
                <div className="flex items-center gap-2 flex-wrap">
                  <h2 className="font-display text-xl font-semibold text-slate-900 truncate">
                    {user.name}
                  </h2>
                  <span className="badge bg-teal-50 text-teal-800 border border-teal-200">
                    <CheckCircle2 className="w-3 h-3" />
                    Active Session
                  </span>
                </div>
                <p className="text-sm text-slate-600 truncate mt-0.5">{user.email}</p>
              </div>
            </div>

            <div className="flex items-center gap-2 shrink-0">
              <button
                type="button"
                onClick={() => {
                  setShowChangePw((v) => !v);
                  setError(null);
                  setNotice(null);
                }}
                className="btn-secondary text-sm py-2 px-3"
              >
                <KeyRound className="w-4 h-4" />
                Change Password
              </button>
              <button
                type="button"
                onClick={signOut}
                className="btn-secondary text-sm py-2 px-3.5"
              >
                <LogOut className="w-4 h-4" />
                Sign out
              </button>
            </div>
          </div>

          {notice && (
            <div className="rounded-lg bg-emerald-50 border border-emerald-200 px-3.5 py-2.5 text-sm text-emerald-800 flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 shrink-0" />
              <span>{notice}</span>
            </div>
          )}
          {error && (
            <div className="rounded-lg bg-rose-50 border border-rose-200 px-3.5 py-2.5 text-sm text-rose-700 flex items-center gap-2">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {showChangePw && (
            <form onSubmit={handleChangePassword} className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-3">
              <h3 className="text-sm font-semibold text-slate-900">Change Password</h3>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <input
                  type="password"
                  required
                  value={curPw}
                  onChange={(e) => setCurPw(e.target.value)}
                  placeholder="Current password"
                  className="input-field text-sm py-2 bg-white"
                />
                <input
                  type="password"
                  required
                  minLength={8}
                  value={chgNewPw}
                  onChange={(e) => setChgNewPw(e.target.value)}
                  placeholder="New password (8+ chars)"
                  className="input-field text-sm py-2 bg-white"
                />
                <input
                  type="password"
                  required
                  minLength={8}
                  value={chgConfirmPw}
                  onChange={(e) => setChgConfirmPw(e.target.value)}
                  placeholder="Confirm new password"
                  className="input-field text-sm py-2 bg-white"
                />
              </div>
              <div className="flex justify-end gap-2">
                <button type="button" onClick={() => setShowChangePw(false)} className="btn-secondary text-xs py-1.5 px-3">
                  Cancel
                </button>
                <button type="submit" disabled={submitting} className="btn-primary text-xs py-1.5 px-4">
                  {submitting ? 'Updating…' : 'Update Password'}
                </button>
              </div>
            </form>
          )}

          {/* Linked student profiles */}
          <div className="space-y-3">
            <div className="flex items-center justify-between gap-2">
              <h3 className="text-sm font-semibold text-slate-900">Linked Student Profiles</h3>
              <Link to="/profiles/new" className="link text-xs font-medium">
                + New profile
              </Link>
            </div>

            {user.profiles.length > 0 ? (
              <ul className="list">
                {user.profiles.map((p) => (
                  <li key={p.id}>
                    <Link
                      to={`/profiles/${p.id}`}
                      className="list-row flex items-center justify-between gap-3"
                    >
                      <span className="inline-flex items-center gap-2.5 min-w-0">
                        <User className="w-4 h-4 text-accent-700 shrink-0" />
                        <span className="font-medium text-slate-900 truncate">{p.display_name}</span>
                        <span className="code text-xs hidden sm:inline">{p.id}</span>
                      </span>
                      <span className="inline-flex items-center gap-1 text-xs font-medium text-accent-700 shrink-0">
                        Manage <ArrowRight className="w-3.5 h-3.5" />
                      </span>
                    </Link>
                  </li>
                ))}
              </ul>
            ) : (
              <div className="rounded-lg border border-dashed border-accent-300 bg-accent-50/50 p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                <div>
                  <p className="font-medium text-slate-900 text-sm">
                    No student profile linked yet
                  </p>
                  <p className="text-xs text-slate-600 mt-1">
                    Create your profile to appear in the Teammate Finder, post to the Project Feed, and
                    receive team notifications.
                  </p>
                </div>
                <Link to="/profiles/new?welcome=1" className="btn-primary text-sm shrink-0">
                  <UserPlus className="w-4 h-4" />
                  Create Profile
                </Link>
              </div>
            )}
          </div>

          <div className="pt-4 border-t border-slate-100 flex flex-wrap gap-3">
            <Link to="/my-space" className="btn-primary text-sm">
              <Bookmark className="w-4 h-4" />
              Open My Space
            </Link>
            <Link to="/projects" className="btn-secondary text-sm">
              <Users className="w-4 h-4" />
              Browse Open Projects
            </Link>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto">
      <div className="grid md:grid-cols-12 rounded-2xl overflow-hidden border border-slate-200 bg-white shadow-card">
        {/* Left: Platform context */}
        <div className="md:col-span-5 bg-navy-950 text-white p-7 sm:p-8 flex flex-col justify-between">
          <div>
            <p className="text-[11px] font-mono uppercase tracking-widest text-accent-200">
              GIKI Nexus Account
            </p>
            <h1 className="font-display text-2xl sm:text-3xl font-semibold text-white mt-2 leading-tight">
              {mode === 'signup'
                ? 'Create your account'
                : mode === 'forgot'
                ? 'Reset your password'
                : 'Login to GIKI Nexus'}
            </h1>
            <p className="mt-3 text-sm text-slate-300 leading-relaxed">
              Sign up or log in with any email address to manage your student profile, FYP &amp; project teams, and feed posts.
            </p>

            <ul className="mt-7 space-y-4 text-sm">
              <li className="flex items-start gap-3">
                <ShieldCheck className="w-4 h-4 text-teal-400 mt-0.5 shrink-0" />
                <span className="text-slate-200">
                  Automatic ownership of your student profile, projects, and feed posts across devices.
                </span>
              </li>
              <li className="flex items-start gap-3">
                <Sparkles className="w-4 h-4 text-accent-300 mt-0.5 shrink-0" />
                <span className="text-slate-200">
                  Sync join requests, team approvals, and notifications in My Space.
                </span>
              </li>
              <li className="flex items-start gap-3">
                <Users className="w-4 h-4 text-teal-400 mt-0.5 shrink-0" />
                <span className="text-slate-200">
                  Your email stays private until you approve a team connection.
                </span>
              </li>
            </ul>
          </div>

          <p className="mt-8 pt-5 border-t border-navy-800 text-xs text-slate-400">
            Course catalog, faculty, research areas, and the AI Assistant remain open without login.
          </p>
        </div>

        {/* Right: Interactive Login / Sign Up / Forgot Password */}
        <div className="md:col-span-7 p-7 sm:p-9 flex flex-col justify-between">
          <div>
            {/* Mode Switcher */}
            <div className="inline-flex rounded-lg bg-slate-100 p-1 text-sm mb-6" role="tablist">
              <button
                type="button"
                role="tab"
                aria-selected={mode === 'login'}
                onClick={() => switchMode('login')}
                className={`px-3.5 py-1.5 rounded-md font-medium transition-colors ${
                  mode === 'login'
                    ? 'bg-white text-slate-900 shadow-sm'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                Log in
              </button>
              <button
                type="button"
                role="tab"
                aria-selected={mode === 'signup'}
                onClick={() => switchMode('signup')}
                className={`px-3.5 py-1.5 rounded-md font-medium transition-colors ${
                  mode === 'signup'
                    ? 'bg-white text-slate-900 shadow-sm'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                Sign up
              </button>
              <button
                type="button"
                role="tab"
                aria-selected={mode === 'forgot'}
                onClick={() => switchMode('forgot')}
                className={`px-3.5 py-1.5 rounded-md font-medium transition-colors ${
                  mode === 'forgot'
                    ? 'bg-white text-slate-900 shadow-sm'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                Forgot password
              </button>
            </div>

            {notice && (
              <div className="mb-4 rounded-lg bg-emerald-50 border border-emerald-200 px-3.5 py-2.5 text-sm text-emerald-800 flex items-start gap-2">
                <CheckCircle2 className="w-4 h-4 mt-0.5 shrink-0" />
                <span>{notice}</span>
              </div>
            )}

            {error && (
              <div
                role="alert"
                className="mb-4 rounded-lg bg-rose-50 border border-rose-200 px-3.5 py-2.5 text-sm text-rose-700 flex items-start gap-2"
              >
                <AlertCircle className="w-4 h-4 mt-0.5 shrink-0" />
                <span>{error}</span>
              </div>
            )}

            {mode === 'login' && (
              <form onSubmit={handleLoginSubmit} className="space-y-4">
                <div>
                  <label className="text-xs font-semibold text-slate-700 block mb-1">Email address</label>
                  <div className="relative">
                    <Mail className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
                    <input
                      type="email"
                      required
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      placeholder="you@example.com"
                      className="input-field text-sm py-2.5 pl-9"
                    />
                  </div>
                </div>

                <div>
                  <div className="flex items-center justify-between mb-1">
                    <label className="text-xs font-semibold text-slate-700">Password</label>
                    <button
                      type="button"
                      onClick={() => switchMode('forgot')}
                      className="text-xs font-medium text-accent-700 hover:underline"
                    >
                      Forgot password?
                    </button>
                  </div>
                  <div className="relative">
                    <Lock className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
                    <input
                      type={showPassword ? 'text' : 'password'}
                      required
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      placeholder="Enter your password"
                      className="input-field text-sm py-2.5 pl-9 pr-10"
                    />
                    <button
                      type="button"
                      onClick={() => setShowPassword((v) => !v)}
                      className="absolute right-2.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600 p-1"
                      aria-label={showPassword ? 'Hide password' : 'Show password'}
                    >
                      {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                    </button>
                  </div>
                </div>

                <button
                  type="submit"
                  disabled={submitting}
                  className="btn-primary w-full py-2.5 text-sm justify-center disabled:opacity-50"
                >
                  {submitting ? 'Logging in…' : 'Log in'}
                </button>
              </form>
            )}

            {mode === 'signup' && (
              <form onSubmit={handleSignupSubmit} className="space-y-4">
                <div>
                  <label className="text-xs font-semibold text-slate-700 block mb-1">Full name</label>
                  <div className="relative">
                    <User className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
                    <input
                      type="text"
                      required
                      minLength={2}
                      value={name}
                      onChange={(e) => setName(e.target.value)}
                      placeholder="e.g. Sarah Khan"
                      className="input-field text-sm py-2.5 pl-9"
                    />
                  </div>
                </div>

                <div>
                  <label className="text-xs font-semibold text-slate-700 block mb-1">Email address</label>
                  <div className="relative">
                    <Mail className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
                    <input
                      type="email"
                      required
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      placeholder="you@example.com"
                      className="input-field text-sm py-2.5 pl-9"
                    />
                  </div>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div>
                    <label className="text-xs font-semibold text-slate-700 block mb-1">Password</label>
                    <input
                      type={showPassword ? 'text' : 'password'}
                      required
                      minLength={8}
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      placeholder="Min 8 characters"
                      className="input-field text-sm py-2.5"
                    />
                  </div>
                  <div>
                    <label className="text-xs font-semibold text-slate-700 block mb-1">Confirm password</label>
                    <input
                      type={showPassword ? 'text' : 'password'}
                      required
                      minLength={8}
                      value={confirmPassword}
                      onChange={(e) => setConfirmPassword(e.target.value)}
                      placeholder="Re-enter password"
                      className="input-field text-sm py-2.5"
                    />
                  </div>
                </div>

                <label className="flex items-center gap-2 text-xs text-slate-600 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={showPassword}
                    onChange={(e) => setShowPassword(e.target.checked)}
                  />
                  <span>Show passwords</span>
                </label>

                <button
                  type="submit"
                  disabled={submitting}
                  className="btn-primary w-full py-2.5 text-sm justify-center disabled:opacity-50"
                >
                  {submitting ? 'Creating account…' : 'Create account'}
                </button>
              </form>
            )}

            {mode === 'forgot' && (
              <div className="space-y-4">
                {!resetRequested ? (
                  <form onSubmit={handleRequestReset} className="space-y-4">
                    <p className="text-sm text-slate-600">
                      Enter the email address for your account to receive a single-use 15-minute reset code.
                    </p>
                    <div>
                      <label className="text-xs font-semibold text-slate-700 block mb-1">Account email</label>
                      <div className="relative">
                        <Mail className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
                        <input
                          type="email"
                          required
                          value={email}
                          onChange={(e) => setEmail(e.target.value)}
                          placeholder="you@example.com"
                          className="input-field text-sm py-2.5 pl-9"
                        />
                      </div>
                    </div>
                    <button
                      type="submit"
                      disabled={submitting}
                      className="btn-primary w-full py-2.5 text-sm justify-center disabled:opacity-50"
                    >
                      {submitting ? 'Generating code…' : 'Send reset code'}
                    </button>
                  </form>
                ) : (
                  <form onSubmit={handleResetPasswordSubmit} className="space-y-4">
                    {devResetCode && (
                      <div className="rounded-lg bg-sky-50 border border-sky-200 p-3 text-xs text-sky-900">
                        <p className="font-semibold">Local Dev Reset Code (no SMTP configured):</p>
                        <p className="font-mono text-sm font-bold tracking-wider mt-1 select-all">{devResetCode}</p>
                      </div>
                    )}

                    <div>
                      <label className="text-xs font-semibold text-slate-700 block mb-1">Reset code</label>
                      <input
                        type="text"
                        required
                        value={resetCode}
                        onChange={(e) => setResetCode(e.target.value)}
                        placeholder="8-character reset code"
                        className="input-field text-sm py-2.5 font-mono uppercase"
                      />
                    </div>

                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                      <div>
                        <label className="text-xs font-semibold text-slate-700 block mb-1">New password</label>
                        <input
                          type="password"
                          required
                          minLength={8}
                          value={newPassword}
                          onChange={(e) => setNewPassword(e.target.value)}
                          placeholder="Min 8 characters"
                          className="input-field text-sm py-2.5"
                        />
                      </div>
                      <div>
                        <label className="text-xs font-semibold text-slate-700 block mb-1">Confirm new password</label>
                        <input
                          type="password"
                          required
                          minLength={8}
                          value={confirmNewPassword}
                          onChange={(e) => setConfirmNewPassword(e.target.value)}
                          placeholder="Re-enter password"
                          className="input-field text-sm py-2.5"
                        />
                      </div>
                    </div>

                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        onClick={() => {
                          setResetRequested(false);
                          setDevResetCode(null);
                          setError(null);
                        }}
                        className="btn-secondary py-2.5 px-4 text-sm"
                      >
                        Back
                      </button>
                      <button
                        type="submit"
                        disabled={submitting}
                        className="btn-primary flex-1 py-2.5 text-sm justify-center disabled:opacity-50"
                      >
                        {submitting ? 'Resetting…' : 'Reset password'}
                      </button>
                    </div>
                  </form>
                )}
              </div>
            )}
          </div>

          <div className="mt-8 pt-4 border-t border-slate-100 flex items-center justify-between text-xs text-slate-500">
            <span>
              {mode === 'signup'
                ? 'Already have an account?'
                : mode === 'forgot'
                ? 'Remembered your password?'
                : 'New to GIKI Nexus?'}
            </span>
            <button
              type="button"
              onClick={() => switchMode(mode === 'login' ? 'signup' : 'login')}
              className="link font-medium"
            >
              {mode === 'login' ? 'Create an account' : 'Back to Log in'}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default AuthPage;
