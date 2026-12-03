import React, { useEffect, useState } from 'react';
import { useNavigate, Link, useSearchParams } from 'react-router-dom';
import {
  ArrowLeft,
  UserCheck,
  ShieldAlert,
  CheckCircle2,
  Lock,
  Sparkles,
} from 'lucide-react';
import { createProfile } from '../services/api';
import { useSaved } from '../context/SavedContext';
import { useAuth } from '../context/AuthContext';
import { PageHeader } from '../components/ui/Page';
import TagAutocompleteInput from '../components/ui/TagAutocompleteInput';
import {
  SKILL_SUGGESTIONS,
  DOMAIN_SUGGESTIONS,
  ROLE_SUGGESTIONS,
  RESEARCH_SUGGESTIONS,
  CONTRIBUTOR_ROLES,
} from '../components/teammates/suggestions';
import type { ContributorRole } from '../types';

export const CreateProfilePage: React.FC = () => {
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const { saveKey } = useSaved();
  const { config, user, refresh } = useAuth();
  const isWelcome = params.get('welcome') === '1';

  const [displayName, setDisplayName] = useState('');
  const [email, setEmail] = useState('');
  const [contributorRole, setContributorRole] = useState<ContributorRole>('UNDERGRAD');
  const [programme, setProgramme] = useState('Computer Science');
  const [academicYear, setAcademicYear] = useState<number>(3);
  const [skills, setSkills] = useState<string[]>([]);
  const [interests, setInterests] = useState<string[]>([]);
  const [domains, setDomains] = useState<string[]>([]);
  const [roles, setRoles] = useState<string[]>([]);
  const [availability, setAvailability] = useState('10-15 hrs/week');
  const [experience, setExperience] = useState('');
  const [bio, setBio] = useState('');
  const [projectIdeas, setProjectIdeas] = useState('');
  const [visibility, setVisibility] = useState('PUBLIC');
  const [contactPref, setContactPref] = useState('UPON_REQUEST');

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [createdProfile, setCreatedProfile] = useState<{
    id: string;
    display_name: string;
  } | null>(null);

  useEffect(() => {
    if (user) {
      setEmail(user.email);
      setDisplayName((prev) => (prev.trim() ? prev : user.name));
    }
  }, [user]);

  const roleConfig =
    CONTRIBUTOR_ROLES.find((r) => r.value === contributorRole) || CONTRIBUTOR_ROLES[0];

  const signInRequiredAndMissing = Boolean(config?.enabled && config.require_sign_in && !user);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);

    try {
      const payload = {
        display_name: displayName.trim(),
        email: email.trim(),
        contributor_role: contributorRole,
        programme: programme.trim(),
        academic_year: roleConfig.hasYear ? academicYear : 0,
        technical_skills: skills,
        research_interests: interests,
        preferred_domains: domains,
        preferred_roles: roles,
        availability: availability.trim() || 'flexible',
        previous_experience: experience.trim() || undefined,
        bio: bio.trim() || undefined,
        project_ideas: projectIdeas.trim() || undefined,
        visibility,
        contact_preference: contactPref,
      };

      const result = await createProfile(payload);
      setCreatedProfile({
        id: result.id,
        display_name: result.display_name,
      });

      // Silently store fallback key in browser storage for non-signed-in sessions
      saveKey({
        entityId: result.id,
        entityType: 'profile',
        title: result.display_name,
        key: result.ownership_key,
        createdAt: new Date().toISOString(),
      });
      await refresh();
    } catch (err: any) {
      setError(err.message || 'Failed to create profile');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6 max-w-3xl pb-12">
      <PageHeader
        back={{ to: '/profiles', label: 'Teammates' }}
        title="Create your profile"
        description="List your skills, research areas, and interests so students, MS/PhD scholars, researchers, and faculty at GIKI can collaborate with you."
      />

      {/* Account Status Banner */}
      {!createdProfile && user && (
        <div className="rounded-xl border border-teal-200 bg-teal-50/70 p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex items-start gap-3">
            <CheckCircle2 className="w-5 h-5 text-teal-700 mt-0.5 shrink-0" />
            <div className="text-sm">
              <p className="font-medium text-slate-900">
                {isWelcome
                  ? `Welcome, ${user.name}! Finish setting up your GIKI Nexus profile.`
                  : `Signed in as ${user.name} (${user.email})`}
              </p>
              <p className="text-xs text-slate-600 mt-0.5">
                This profile links automatically to your account so you can edit it or manage project teams from any device.
              </p>
              {user.profiles.length > 0 && (
                <p className="text-xs text-slate-700 mt-1.5">
                  You already have a profile:{' '}
                  {user.profiles.map((p, idx) => (
                    <React.Fragment key={p.id}>
                      {idx > 0 && ', '}
                      <Link to={`/profiles/${p.id}`} className="link font-medium">
                        {p.display_name}
                      </Link>
                    </React.Fragment>
                  ))}
                </p>
              )}
            </div>
          </div>
        </div>
      )}

      {!createdProfile && !user && (
        <div className="rounded-xl border border-accent-200 bg-accent-50/60 p-4 sm:p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <p className="text-sm font-semibold text-slate-900">
              {config?.require_sign_in
                ? 'Log in or create an account to continue'
                : 'Log in to manage your profile anywhere'}
            </p>
            <p className="text-xs text-slate-600 mt-1">
              Create an account with any email and password to manage your profile, posts, and team requests from any browser.
            </p>
          </div>
          <div className="flex items-center gap-2 shrink-0">
            <Link to="/login" className="btn-secondary text-xs py-2 px-3">Log in</Link>
            <Link to="/signup" className="btn-primary text-xs py-2 px-3">Sign up</Link>
          </div>
        </div>
      )}

      {/* Clean Success View */}
      {createdProfile ? (
        <div className="panel border-emerald-300 space-y-5">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-full bg-emerald-100 text-emerald-600 flex items-center justify-center flex-shrink-0">
              <CheckCircle2 className="w-6 h-6" />
            </div>
            <div>
              <h2 className="text-lg font-semibold text-slate-900">Profile Created!</h2>
              <p className="text-sm text-slate-500">
                {createdProfile.display_name} is now live on GIKI Nexus ({roleConfig.shortLabel} · {programme}).
              </p>
            </div>
          </div>

          <p className="text-sm text-slate-600 leading-relaxed">
            {user
              ? 'Your profile is linked to your account. You can edit your details, post on the feed, start projects, or express interest anytime.'
              : 'Your profile is live and remembered in this browser. Log in or sign up anytime to access it across devices.'}
          </p>

          <div className="flex flex-wrap items-center justify-end gap-2.5 pt-2">
            <Link to="/feed" className="btn-secondary text-sm py-2 px-4">
              Go to Project Feed
            </Link>
            <Link to="/projects" className="btn-secondary text-sm py-2 px-4">
              Browse Projects
            </Link>
            <Link to={`/profiles/${createdProfile.id}`} className="btn-primary text-sm py-2 px-4">
              View Your Profile
            </Link>
          </div>
        </div>
      ) : (
        /* Form View */
        <form onSubmit={handleSubmit} className="panel space-y-6">
          {/* Section 1: Basic Information */}
          <div className="space-y-4">
            <h2 className="section-title mb-1">
              1. Basic Information
            </h2>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="text-sm font-semibold text-slate-700 block mb-1">
                  Full Display Name <span className="text-rose-500">*</span>
                </label>
                <input
                  type="text"
                  required
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                  placeholder="e.g. Sarah Khan"
                  className="input-field text-sm py-2"
                />
              </div>

              <div>
                <div className="flex items-center justify-between gap-2 mb-1">
                  <label className="text-sm font-semibold text-slate-700">
                    Email <span className="text-rose-500">*</span>
                  </label>
                  {user && (
                    <span className="text-[11px] font-medium text-teal-700 bg-teal-50 border border-teal-200 px-1.5 py-0.5 rounded">
                      Linked to Account
                    </span>
                  )}
                </div>
                <input
                  type="email"
                  required
                  value={email}
                  readOnly={Boolean(user)}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="name@example.com or user@giki.edu.pk"
                  className={`input-field text-sm py-2 ${user ? 'bg-slate-50 text-slate-600 cursor-not-allowed' : ''}`}
                />
                <span className="text-xs text-slate-400 mt-0.5 block">
                  {user
                    ? 'Bound to your signed-in account; shared only upon mutual approval.'
                    : 'Never displayed publicly; shared only upon mutual approval.'}
                </span>
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div>
                <label className="text-sm font-semibold text-slate-700 block mb-1">
                  Role at GIKI <span className="text-rose-500">*</span>
                </label>
                <select
                  value={contributorRole}
                  onChange={(e) => {
                    const nextRole = e.target.value as ContributorRole;
                    setContributorRole(nextRole);
                    const cfg = CONTRIBUTOR_ROLES.find((r) => r.value === nextRole);
                    if (cfg && !cfg.hasYear) {
                      setAcademicYear(0);
                    } else if (cfg && cfg.yearOptions.length > 0 && academicYear === 0) {
                      setAcademicYear(cfg.yearOptions[0].value);
                    }
                  }}
                  className="input-field text-sm py-2 cursor-pointer"
                >
                  {CONTRIBUTOR_ROLES.map((r) => (
                    <option key={r.value} value={r.value}>
                      {r.label}
                    </option>
                  ))}
                </select>
              </div>

              <div className={roleConfig.hasYear ? '' : 'sm:col-span-2'}>
                <label className="text-sm font-semibold text-slate-700 block mb-1">
                  {contributorRole === 'FACULTY' || contributorRole === 'RESEARCHER'
                    ? 'Department / Lab'
                    : 'Department / Programme'}{' '}
                  <span className="text-rose-500">*</span>
                </label>
                <select
                  value={programme}
                  onChange={(e) => setProgramme(e.target.value)}
                  className="input-field text-sm py-2 cursor-pointer"
                >
                  <option value="Computer Science">Computer Science (FCSE)</option>
                  <option value="Artificial Intelligence">Artificial Intelligence (FCSE)</option>
                  <option value="Software Engineering">Software Engineering (FCSE)</option>
                  <option value="Data Science">Data Science (FCSE)</option>
                  <option value="Cyber Security">Cyber Security (FCSE)</option>
                  <option value="Electrical Engineering">Electrical Engineering (FEE)</option>
                  <option value="Mechanical Engineering">Mechanical Engineering (FME)</option>
                  <option value="Civil Engineering">Civil Engineering (FCE)</option>
                  <option value="Chemical Engineering">Chemical Engineering (FCME)</option>
                  <option value="Materials Engineering">Materials Engineering (FMCE)</option>
                  <option value="Engineering Sciences">Engineering Sciences (FES)</option>
                  <option value="Management Sciences">Management Sciences (MGS)</option>
                </select>
              </div>

              {roleConfig.hasYear && (
                <div>
                  <label className="text-sm font-semibold text-slate-700 block mb-1">
                    Year <span className="text-rose-500">*</span>
                  </label>
                  <select
                    value={academicYear}
                    onChange={(e) => setAcademicYear(parseInt(e.target.value, 10))}
                    className="input-field text-sm py-2 cursor-pointer"
                  >
                    {roleConfig.yearOptions.map((y) => (
                      <option key={y.value} value={y.value}>
                        {y.label}
                      </option>
                    ))}
                  </select>
                </div>
              )}
            </div>
          </div>

          {/* Section 2: Technical Skills & Interests */}
          <div className="space-y-4">
            <h2 className="section-title mb-1">
              2. Skills & Project Domains
            </h2>

            <div>
              <label className="text-sm font-semibold text-slate-700 block mb-1">
                Technical Skills
              </label>
              <TagAutocompleteInput
                value={skills}
                onChange={setSkills}
                suggestions={SKILL_SUGGESTIONS}
                placeholder="Python, PyTorch, React, Embedded C, ROS2, Figma..."
                ariaLabel="Technical Skills"
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="text-sm font-semibold text-slate-700 block mb-1">
                  Preferred Project Domains
                </label>
                <TagAutocompleteInput
                  value={domains}
                  onChange={setDomains}
                  suggestions={DOMAIN_SUGGESTIONS}
                  placeholder="Machine Learning, IoT, Web, Robotics..."
                  ariaLabel="Preferred Project Domains"
                />
              </div>

              <div>
                <label className="text-sm font-semibold text-slate-700 block mb-1">
                  Preferred Roles
                </label>
                <TagAutocompleteInput
                  value={roles}
                  onChange={setRoles}
                  suggestions={ROLE_SUGGESTIONS}
                  placeholder="Backend Lead, ML Engineer, UI Designer..."
                  ariaLabel="Preferred Roles"
                />
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="text-sm font-semibold text-slate-700 block mb-1">
                  Research Interests
                </label>
                <TagAutocompleteInput
                  value={interests}
                  onChange={setInterests}
                  suggestions={RESEARCH_SUGGESTIONS}
                  placeholder="Computer Vision, Renewable Energy..."
                  ariaLabel="Research Interests"
                />
              </div>

              <div>
                <label className="text-sm font-semibold text-slate-700 block mb-1">
                  Weekly Availability
                </label>
                <input
                  type="text"
                  value={availability}
                  onChange={(e) => setAvailability(e.target.value)}
                  placeholder="e.g. 10-15 hrs/week or Flexible"
                  className="input-field text-sm py-2"
                />
              </div>
            </div>
          </div>

          {/* Section 3: Biography & Project Concepts */}
          <div className="space-y-4">
            <h2 className="section-title mb-1">
              3. About & Experience
            </h2>

            <div>
              <label className="text-sm font-semibold text-slate-700 block mb-1">
                Short Biography / Motivation
              </label>
              <textarea
                rows={3}
                value={bio}
                onChange={(e) => setBio(e.target.value)}
                placeholder="Brief summary of your academic background and interests..."
                className="input-field text-sm py-2"
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="text-sm font-semibold text-slate-700 block mb-1">
                  Previous Project Experience
                </label>
                <textarea
                  rows={2}
                  value={experience}
                  onChange={(e) => setExperience(e.target.value)}
                  placeholder="Key past projects, hackathons, or internships..."
                  className="input-field text-sm py-2"
                />
              </div>

              <div>
                <label className="text-sm font-semibold text-slate-700 block mb-1">
                  Project Ideas You Want to Build
                </label>
                <textarea
                  rows={2}
                  value={projectIdeas}
                  onChange={(e) => setProjectIdeas(e.target.value)}
                  placeholder="Any proposed capstone or startup concepts..."
                  className="input-field text-sm py-2"
                />
              </div>
            </div>
          </div>

          {/* Section 4: Privacy Settings */}
          <div className="space-y-4">
            <h2 className="section-title flex items-center gap-2 mb-1">
              <Lock className="w-3.5 h-3.5 text-slate-500" />
              <span>4. Privacy & Contact Sharing Controls</span>
            </h2>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="text-sm font-semibold text-slate-700 block mb-1">
                  Profile Visibility
                </label>
                <select
                  value={visibility}
                  onChange={(e) => setVisibility(e.target.value)}
                  className="input-field text-sm py-2 cursor-pointer"
                >
                  <option value="PUBLIC">PUBLIC (Searchable with name & bio)</option>
                  <option value="ANONYMOUS">ANONYMOUS (Masked display name & bio)</option>
                  <option value="UNLISTED">UNLISTED (Excluded from discovery)</option>
                </select>
                <span className="text-xs text-slate-400 mt-0.5 block">
                  You can change visibility at any time using your key.
                </span>
              </div>

              <div>
                <label className="text-sm font-semibold text-slate-700 block mb-1">
                  Email Sharing Preference
                </label>
                <select
                  value={contactPref}
                  onChange={(e) => setContactPref(e.target.value)}
                  className="input-field text-sm py-2 cursor-pointer"
                >
                  <option value="UPON_REQUEST">UPON REQUEST (Recommended — consent required)</option>
                  <option value="OPEN">OPEN (Share with approved team / registered students)</option>
                  <option value="DISABLED">DISABLED (Do not share contact email)</option>
                </select>
              </div>
            </div>
          </div>

          {error && <p className="text-sm text-rose-600">{error}</p>}

          <div className="flex items-center justify-end gap-3 pt-3 border-t border-slate-100">
            <button
              type="button"
              onClick={() => navigate('/profiles')}
              className="btn-secondary text-sm py-2 px-4"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting || signInRequiredAndMissing}
              className="btn-primary text-sm py-2 px-5 disabled:opacity-50"
            >
              {submitting ? 'Creating Profile...' : 'Publish Profile'}
            </button>
          </div>
        </form>
      )}
    </div>
  );
};

export default CreateProfilePage;
