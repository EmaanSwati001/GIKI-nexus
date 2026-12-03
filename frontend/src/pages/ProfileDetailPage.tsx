import React, { useState, useEffect } from 'react';
import { useParams, Link, useNavigate } from 'react-router-dom';
import {
  ArrowLeft,
  UserCheck,
  ShieldCheck,
  Sparkles,
  Briefcase,
  ChevronRight,
  Clock,
  Layers,
  Lock,
} from 'lucide-react';
import {
  getProfile,
  getStudentProjectRecommendations,
  updateProfile,
  updateProfileVisibility,
  deactivateProfile,
  deleteProfile,
  getProfileInterests,
  withdrawInterest,
} from '../services/api';
import { StudentProfile, ProjectRecommendation, ProjectInterest } from '../types';
import Badge from '../components/ui/Badge';
import { PageHeader, Section, Facts } from '../components/ui/Page';
import LoadingSpinner from '../components/ui/LoadingSpinner';
import ErrorMessage from '../components/ui/ErrorMessage';
import { useSaved } from '../context/SavedContext';
import { useAuth } from '../context/AuthContext';
import { PROJECT_TYPE_MAP } from '../components/teammates/projectCategories';
import TagAutocompleteInput from '../components/ui/TagAutocompleteInput';
import {
  SKILL_SUGGESTIONS,
  DOMAIN_SUGGESTIONS,
  ROLE_SUGGESTIONS,
  formatContributorMeta,
} from '../components/teammates/suggestions';

export const ProfileDetailPage: React.FC = () => {
  const { profileId } = useParams<{ profileId: string }>();
  const navigate = useNavigate();
  const { storedKeys, removeKey } = useSaved();

  const [profile, setProfile] = useState<StudentProfile | null>(null);
  const [recommendations, setRecommendations] = useState<ProjectRecommendation[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Owner controls (managed via signed-in account or silent browser record)
  const ownerKey = storedKeys.find((k) => k.entityId === profileId)?.key || '';
  const { ownsProfile } = useAuth();
  const signedInOwner = ownsProfile(profileId);
  const canManage = !!ownerKey.trim() || signedInOwner;
  const [visibility, setVisibility] = useState<string>('PUBLIC');
  const [ownerMsg, setOwnerMsg] = useState<string | null>(null);
  const [ownerErr, setOwnerErr] = useState<string | null>(null);
  const [sentInterests, setSentInterests] = useState<ProjectInterest[]>([]);
  const [editMode, setEditMode] = useState(false);
  const [editSkills, setEditSkills] = useState<string[]>([]);
  const [editDomains, setEditDomains] = useState<string[]>([]);
  const [editRoles, setEditRoles] = useState<string[]>([]);
  const [editAvailability, setEditAvailability] = useState('');
  const [editBio, setEditBio] = useState('');
  const [editExperience, setEditExperience] = useState('');
  const [editSaving, setEditSaving] = useState(false);

  useEffect(() => {
    if (!profileId) return;

    setLoading(true);
    setError(null);

    Promise.all([
      getProfile(profileId),
      getStudentProjectRecommendations(profileId).catch(() => []),
    ])
      .then(([prof, recs]) => {
        setProfile(prof);
        setVisibility(prof.visibility);
        setRecommendations(recs);
        setEditSkills(prof.technical_skills || []);
        setEditDomains(prof.preferred_domains || []);
        setEditRoles(prof.preferred_roles || []);
        setEditAvailability(prof.availability || '');
        setEditBio(prof.bio || '');
        setEditExperience(prof.previous_experience || '');
      })
      .catch((err) => {
        setError(err.message || 'Failed to load student profile');
      })
      .finally(() => {
        setLoading(false);
      });
  }, [profileId]);

  const loadSentInterests = () => {
    if (!profileId || !canManage) {
      setSentInterests([]);
      return;
    }
    getProfileInterests(profileId, ownerKey.trim())
      .then((list) => {
        setSentInterests(list);
        setOwnerErr(null);
      })
      .catch(() => {
        setSentInterests([]);
      });
  };

  useEffect(loadSentInterests, [profileId, ownerKey, signedInOwner]);

  const handleWithdraw = async (interestId: string) => {
    if (!window.confirm('Withdraw this request? The project owner will be notified.')) return;
    try {
      await withdrawInterest(interestId, ownerKey.trim());
      loadSentInterests();
    } catch (err: any) {
      setOwnerErr(err.message || 'Failed to withdraw request');
    }
  };

  const handleUpdateVisibility = async () => {
    if (!profileId || !canManage) return;
    setOwnerErr(null);
    setOwnerMsg(null);
    try {
      const updated = await updateProfileVisibility(profileId, visibility, ownerKey);
      setProfile(updated);
      setOwnerMsg('Profile visibility updated successfully.');
    } catch (err: any) {
      setOwnerErr(err.message || 'Visibility update failed');
    }
  };

  const handleSaveProfileEdit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!profileId || !canManage) return;
    setEditSaving(true);
    setOwnerErr(null);
    setOwnerMsg(null);
    try {
      const updated = await updateProfile(
        profileId,
        {
          technical_skills: editSkills,
          preferred_domains: editDomains,
          preferred_roles: editRoles,
          availability: editAvailability.trim() || 'flexible',
          bio: editBio.trim() || undefined,
          previous_experience: editExperience.trim() || undefined,
        },
        ownerKey.trim()
      );
      setProfile(updated);
      setEditMode(false);
      setOwnerMsg('Profile details updated successfully.');
      getStudentProjectRecommendations(profileId).then(setRecommendations).catch(() => {});
    } catch (err: any) {
      setOwnerErr(err.message || 'Failed to update profile');
    } finally {
      setEditSaving(false);
    }
  };

  const handleDeactivate = async () => {
    if (!profileId || !canManage) return;
    if (!confirm('Are you sure you want to deactivate your profile? It will be removed from discovery.')) return;
    try {
      await deactivateProfile(profileId, ownerKey);
      alert('Profile deactivated.');
      navigate('/profiles');
    } catch (err: any) {
      setOwnerErr(err.message || 'Deactivation failed');
    }
  };

  const handleDeleteProfile = async () => {
    if (!profileId || !canManage) return;
    if (!confirm('Permanently delete this profile and all owned projects? This cannot be undone.')) return;
    try {
      await deleteProfile(profileId, ownerKey.trim());
      removeKey(profileId);
      navigate('/profiles');
    } catch (err: any) {
      setOwnerErr(err.message || 'Failed to delete profile');
    }
  };

  if (loading) {
    return <LoadingSpinner size="lg" message="Loading student profile..." />;
  }

  if (error || !profile) {
    return (
      <div className="space-y-4">
        <button onClick={() => navigate('/profiles')} className="btn-ghost text-sm">
          <ArrowLeft className="w-3.5 h-3.5" /> Back to Directory
        </button>
        <ErrorMessage
          message={error || `Profile '${profileId}' not found.`}
          onRetry={() => window.location.reload()}
        />
      </div>
    );
  }

  return (
    <div className="space-y-8 max-w-5xl">
      <PageHeader
        back={{ to: '/profiles', label: 'Teammates' }}
        title={profile.is_anonymous ? 'Anonymous contributor' : profile.display_name}
        description={`${formatContributorMeta(profile.contributor_role, profile.programme, profile.academic_year)} · ${profile.availability}`}
      >
        {!profile.is_anonymous && profile.bio && (
          <p className="mt-4 text-slate-700 leading-relaxed whitespace-pre-line max-w-3xl">{profile.bio}</p>
        )}
        <Facts
          className="mt-6"
          items={[
            { label: 'Skills', value: profile.technical_skills?.length ? profile.technical_skills.join(', ') : 'None listed' },
            { label: 'Wants to be', value: profile.preferred_roles?.length ? profile.preferred_roles.join(', ') : null },
            { label: 'Interested in', value: [...(profile.preferred_domains || []), ...(profile.research_interests || [])].filter((v, i, a) => a.indexOf(v) === i).join(', ') || null },
          ]}
        />
        <p className="mt-4 text-sm text-slate-500">
          Email stays private until this contributor accepts a request to collaborate on a project.
        </p>
      </PageHeader>

      {(profile.previous_experience || profile.project_ideas) && (
        <div className="grid sm:grid-cols-2 gap-x-10">
          {profile.previous_experience && (
            <Section title="Experience">
              <p className="text-slate-700 leading-relaxed">{profile.previous_experience}</p>
            </Section>
          )}
          {profile.project_ideas && (
            <Section title="Project ideas">
              <p className="text-slate-700 leading-relaxed">{profile.project_ideas}</p>
            </Section>
          )}
        </div>
      )}

      {/* Recommended Projects for this student */}
      <section>
        <h2 className="section-title mb-3">Projects that fit</h2>
        {recommendations.length > 0 ? (
          <ul className="list">
            {recommendations.map((rec) => {
              const pType = PROJECT_TYPE_MAP[rec.project_type || 'GENERAL'] || PROJECT_TYPE_MAP.GENERAL;
              return (
                <li key={rec.project_id}>
                  <Link to={`/projects/${rec.project_id}`} className="list-row flex items-start gap-4 py-4">
                    <span className="w-12 shrink-0 font-display text-lg font-semibold text-accent-700 text-right" title="Match score">
                      {Math.round(rec.overall_score)}%
                    </span>
                    <span className="flex-1 min-w-0">
                      <span className="flex flex-wrap items-center gap-2 font-medium text-slate-900">
                        <Badge variant={pType.badgeVariant} size="sm">
                          {rec.project_type === 'FYP' && rec.details?.is_idfyp ? 'IDFYP' : pType.shortLabel}
                        </Badge>
                        <span>{rec.project_title}</span>
                      </span>
                      <span className="block mt-1 text-sm text-slate-600">{rec.explanation}</span>
                    </span>
                  </Link>
                </li>
              );
            })}
          </ul>
        ) : (
          <p className="text-sm text-slate-500">No open projects match this profile yet.</p>
        )}
      </section>

      {/* Profile Owner Settings Box (only shown to the profile owner) */}
      {canManage && (
      <div className="panel space-y-5">
        <div className="flex items-center justify-between">
          <h2 className="section-title">Manage this profile</h2>
          <div className="flex items-center gap-2">
            <button
              onClick={() => setEditMode((v) => !v)}
              className="btn-secondary text-sm py-1 px-2.5"
            >
              {editMode ? 'Cancel Edit' : 'Edit Profile'}
            </button>
            <button
              onClick={handleDeleteProfile}
              className="btn-secondary text-sm py-1 px-2.5 text-rose-700 border-rose-200 hover:bg-rose-50"
            >
              Delete Profile
            </button>
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 max-w-xl">
          <div>
            <label className="eyebrow block mb-1">
              Visibility Status
            </label>
            <select
              value={visibility}
              onChange={(e) => setVisibility(e.target.value)}
              className="input-field text-sm py-1.5 cursor-pointer"
            >
              <option value="PUBLIC">PUBLIC (Searchable with name)</option>
              <option value="ANONYMOUS">ANONYMOUS (Masked name/bio)</option>
              <option value="UNLISTED">UNLISTED (Excluded from discovery)</option>
            </select>
          </div>

          <div className="flex items-end gap-2">
            <button
              onClick={handleUpdateVisibility}
              className="btn-primary text-sm py-1.5 px-3"
            >
              Save Visibility
            </button>
            <button
              onClick={handleDeactivate}
              className="btn-secondary text-sm py-1.5 px-3 text-rose-700 hover:bg-rose-50"
            >
              Deactivate
            </button>
          </div>
        </div>

        {editMode && canManage && (
          <form onSubmit={handleSaveProfileEdit} className="p-4 rounded-xl bg-white border border-slate-200 space-y-3">
            <h3 className="eyebrow">Edit Profile Details</h3>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="text-xs font-semibold text-slate-600 block mb-1">Technical Skills</label>
                <TagAutocompleteInput
                  value={editSkills}
                  onChange={setEditSkills}
                  suggestions={SKILL_SUGGESTIONS}
                  compact
                  ariaLabel="Technical Skills"
                />
              </div>
              <div>
                <label className="text-xs font-semibold text-slate-600 block mb-1">Preferred Domains</label>
                <TagAutocompleteInput
                  value={editDomains}
                  onChange={setEditDomains}
                  suggestions={DOMAIN_SUGGESTIONS}
                  compact
                  ariaLabel="Preferred Domains"
                />
              </div>
              <div>
                <label className="text-xs font-semibold text-slate-600 block mb-1">Preferred Roles</label>
                <TagAutocompleteInput
                  value={editRoles}
                  onChange={setEditRoles}
                  suggestions={ROLE_SUGGESTIONS}
                  compact
                  ariaLabel="Preferred Roles"
                />
              </div>
              <div>
                <label className="text-xs font-semibold text-slate-600 block mb-1">Availability</label>
                <input type="text" value={editAvailability} onChange={(e) => setEditAvailability(e.target.value)} className="input-field text-sm py-1.5" />
              </div>
            </div>
            <div>
              <label className="text-xs font-semibold text-slate-600 block mb-1">Bio</label>
              <textarea rows={2} value={editBio} onChange={(e) => setEditBio(e.target.value)} className="input-field text-sm py-1.5" />
            </div>
            <div>
              <label className="text-xs font-semibold text-slate-600 block mb-1">Previous Experience</label>
              <textarea rows={2} value={editExperience} onChange={(e) => setEditExperience(e.target.value)} className="input-field text-sm py-1.5" />
            </div>
            <div className="flex justify-end">
              <button type="submit" disabled={editSaving} className="btn-primary text-sm py-1.5 px-4">
                {editSaving ? 'Saving...' : 'Save Profile'}
              </button>
            </div>
          </form>
        )}

        {ownerMsg && <p className="text-sm text-emerald-700 font-medium">{ownerMsg}</p>}
        {ownerErr && <p className="text-sm text-rose-600 font-medium">{ownerErr}</p>}

        {/* Sent Interest Requests (Applicant View) */}
        {canManage && sentInterests.length > 0 && (
          <div className="pt-3 border-t border-slate-200/70 space-y-2.5">
            <h3 className="eyebrow">
              Your Sent Project Applications ({sentInterests.length})
            </h3>
            <div className="space-y-2">
              {sentInterests.map((intr) => (
                <div key={intr.id} className="p-3 rounded-lg bg-white border border-slate-200 flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                  <div>
                    <div className="flex items-center gap-2">
                      <Link to={`/projects/${intr.project_id}`} className="text-sm font-semibold text-slate-900 hover:text-sky-700">
                        {intr.project_title || intr.project_id}
                      </Link>
                      <Badge
                        variant={
                          intr.status === 'APPROVED' ? 'emerald'
                            : intr.status === 'REJECTED' ? 'rose'
                            : intr.status === 'WITHDRAWN' ? 'default'
                            : 'amber'
                        }
                        size="sm"
                      >
                        {intr.status}
                      </Badge>
                    </div>
                    {intr.proposed_role && <p className="text-xs text-slate-500 mt-0.5">Role: {intr.proposed_role}</p>}
                  </div>
                  {intr.shared_contact_email && (
                    <div className="text-sm font-medium text-emerald-800 bg-emerald-50 border border-emerald-200 px-2.5 py-1 rounded">
                      Project Owner Email: {intr.shared_contact_email}
                    </div>
                  )}
                  {intr.status === 'PENDING' && (
                    <button
                      onClick={() => handleWithdraw(intr.id)}
                      className="btn-secondary text-sm py-1 px-2.5 text-rose-700 border-rose-200 hover:bg-rose-50"
                    >
                      Withdraw
                    </button>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
      )}
    </div>
  );
};

export default ProfileDetailPage;
