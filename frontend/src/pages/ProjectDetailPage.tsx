import React, { useState, useEffect } from 'react';
import { useParams, Link, useNavigate } from 'react-router-dom';
import {
  ArrowLeft,
  Briefcase,
  Users,
  CheckCircle2,
  XCircle,
  Clock,
  Sparkles,
  Send,
  Key,
  ShieldAlert,
  ChevronRight,
  Mail,
  UserCheck,
  Award,
  UserMinus,
  LogOut,
} from 'lucide-react';
import {
  getProject,
  getProjectRecommendations,
  expressInterest,
  getProjectInterests,
  respondToInterest,
  closeProject,
  updateProject,
  deleteProject,
  removeProjectMember,
} from '../services/api';
import {
  Project,
  CandidateRecommendation,
  ProjectInterest,
  InterestStatus,
} from '../types';
import Badge from '../components/ui/Badge';
import { PageHeader, Facts } from '../components/ui/Page';
import Modal from '../components/ui/Modal';
import LoadingSpinner from '../components/ui/LoadingSpinner';
import ErrorMessage from '../components/ui/ErrorMessage';
import { useSaved } from '../context/SavedContext';
import { useAuth } from '../context/AuthContext';

export const ProjectDetailPage: React.FC = () => {
  const { projectId } = useParams<{ projectId: string }>();
  const navigate = useNavigate();
  const { storedKeys, removeKey } = useSaved();
  const { ownsProfile, user } = useAuth();

  const [project, setProject] = useState<Project | null>(null);
  const [candidates, setCandidates] = useState<CandidateRecommendation[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Interest Modal
  const savedProfiles = storedKeys.filter((k) => k.entityType === 'profile');
  const [interestModalOpen, setInterestModalOpen] = useState(false);
  const [myProfileId, setMyProfileId] = useState(savedProfiles[0]?.entityId || '');
  // The backend requires the applicant profile's ownership key; use the saved one when we have it.
  const [myProfileKeyInput, setMyProfileKeyInput] = useState('');
  const savedMyProfileKey = savedProfiles.find((k) => k.entityId === myProfileId.trim())?.key;
  const myProfileKey = savedMyProfileKey || myProfileKeyInput.trim();
  const [proposedRole, setProposedRole] = useState('');
  const [interestMessage, setInterestMessage] = useState('');
  const [interestSubmitting, setInterestSubmitting] = useState(false);
  const [interestSuccess, setInterestSuccess] = useState<string | null>(null);
  const [interestError, setInterestError] = useState<string | null>(null);

  // Owner Workspace
  const matchedKey = storedKeys.find((k) => k.entityId === projectId)?.key || '';
  const [ownerKey, setOwnerKey] = useState<string>(matchedKey);
  const [interestsList, setInterestsList] = useState<ProjectInterest[]>([]);
  const [ownerLoading, setOwnerLoading] = useState(false);
  const [ownerError, setOwnerError] = useState<string | null>(null);
  const [editMode, setEditMode] = useState(false);
  const [editTitle, setEditTitle] = useState('');
  const [editDescription, setEditDescription] = useState('');
  const [editSkills, setEditSkills] = useState('');
  const [editDomains, setEditDomains] = useState('');
  const [editRoles, setEditRoles] = useState('');
  const [editMembersNeeded, setEditMembersNeeded] = useState(1);
  const [editSaving, setEditSaving] = useState(false);

  useEffect(() => {
    if (!projectId) return;
    setLoading(true);
    setError(null);

    Promise.all([
      getProject(projectId),
      getProjectRecommendations(projectId).catch(() => []),
    ])
      .then(([proj, cands]) => {
        setProject(proj);
        setCandidates(cands);
        setEditTitle(proj.title);
        setEditDescription(proj.description);
        setEditSkills((proj.required_skills || []).join(', '));
        setEditDomains((proj.domains || []).join(', '));
        setEditRoles((proj.preferred_roles || []).join(', '));
        setEditMembersNeeded(proj.additional_members_needed);
      })
      .catch((err) => {
        setError(err.message || 'Failed to load project details');
      })
      .finally(() => {
        setLoading(false);
      });
  }, [projectId]);

  // Signed in as the project owner's GIKI account: no project key needed
  const signedInOwner = !!project && ownsProfile(project.owner_id);
  const canManage = !!ownerKey.trim() || signedInOwner;

  // Load applicant interests when we can act as the owner
  const loadInterests = async (key: string) => {
    if (!projectId || (!key.trim() && !signedInOwner)) return;
    setOwnerLoading(true);
    setOwnerError(null);
    try {
      const list = await getProjectInterests(projectId, key.trim());
      setInterestsList(list);
    } catch (err: any) {
      setOwnerError(err.message || 'Failed to load applicant interests');
    } finally {
      setOwnerLoading(false);
    }
  };

  useEffect(() => {
    if (canManage) {
      loadInterests(ownerKey);
    }
  }, [ownerKey, projectId, signedInOwner]);

  const handleExpressInterest = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!projectId || !myProfileId.trim()) return;

    setInterestSubmitting(true);
    setInterestError(null);
    try {
      await expressInterest(projectId, {
        profile_id: myProfileId.trim(),
        proposed_role: proposedRole.trim() || undefined,
        message: interestMessage.trim() || undefined,
      }, myProfileKey);
      setInterestSuccess(
        'Interest expression submitted successfully! The project owner will review your application.'
      );
    } catch (err: any) {
      setInterestError(err.message || 'Failed to submit expression of interest');
    } finally {
      setInterestSubmitting(false);
    }
  };

  const handleRespond = async (interestId: string, action: InterestStatus) => {
    if (!canManage) return;
    try {
      await respondToInterest(interestId, action, ownerKey);
      loadInterests(ownerKey);
      if (projectId) {
        const refreshed = await getProject(projectId);
        setProject(refreshed);
      }
    } catch (err: any) {
      alert(`Action failed: ${err.message}`);
    }
  };

  // Profile this browser can act as for a member (saved key or signed in)
  const memberKeyFor = (profileId: string): string | null => {
    const saved = storedKeys.find((k) => k.entityType === 'profile' && k.entityId === profileId);
    if (saved) return saved.key;
    return ownsProfile(profileId) ? '' : null;
  };

  const handleRemoveMember = async (profileId: string, name: string, leaving: boolean) => {
    if (!projectId) return;
    const prompt = leaving ? `Leave "${project?.title}"?` : `Remove ${name} from the team?`;
    if (!window.confirm(prompt)) return;
    const key = leaving ? memberKeyFor(profileId) ?? '' : ownerKey;
    try {
      const updated = await removeProjectMember(projectId, profileId, key);
      setProject(updated);
    } catch (err: any) {
      alert(`Action failed: ${err.message}`);
    }
  };

  const handleSaveProjectEdit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!projectId || !canManage) return;
    setEditSaving(true);
    setOwnerError(null);
    const parseList = (s: string) => s.split(',').map((x) => x.trim()).filter(Boolean);
    try {
      const updated = await updateProject(
        projectId,
        {
          title: editTitle.trim(),
          description: editDescription.trim(),
          required_skills: parseList(editSkills),
          domains: parseList(editDomains),
          preferred_roles: parseList(editRoles),
          additional_members_needed: editMembersNeeded,
        },
        ownerKey.trim()
      );
      setProject(updated);
      setEditMode(false);
      getProjectRecommendations(projectId).then(setCandidates).catch(() => {});
    } catch (err: any) {
      setOwnerError(err.message || 'Failed to update project');
    } finally {
      setEditSaving(false);
    }
  };

  const handleDeleteProject = async () => {
    if (!projectId || !canManage) return;
    if (!confirm('Permanently delete this project? This cannot be undone.')) return;
    try {
      await deleteProject(projectId, ownerKey.trim());
      removeKey(projectId);
      navigate('/projects');
    } catch (err: any) {
      setOwnerError(err.message || 'Failed to delete project');
    }
  };

  const handleCloseProject = async () => {
    if (!projectId || !canManage) return;
    if (!confirm('Are you sure you want to close recruitment for this project?')) return;
    try {
      const updated = await closeProject(projectId, ownerKey);
      setProject(updated);
      alert('Recruitment closed successfully.');
    } catch (err: any) {
      alert(`Failed to close project: ${err.message}`);
    }
  };

  if (loading) {
    return <LoadingSpinner size="lg" message="Loading project details..." />;
  }

  if (error || !project) {
    return (
      <div className="space-y-4">
        <button onClick={() => navigate('/projects')} className="btn-ghost text-sm">
          <ArrowLeft className="w-3.5 h-3.5" /> Back to Projects
        </button>
        <ErrorMessage
          message={error || `Project '${projectId}' not found.`}
          onRetry={() => window.location.reload()}
        />
      </div>
    );
  }

  return (
    <div className="space-y-8 max-w-5xl">
      <PageHeader
        back={{ to: '/projects', label: 'Teammates' }}
        eyebrow={
          project.status === 'OPEN'
            ? `Recruiting · ${project.additional_members_needed} ${project.additional_members_needed === 1 ? 'spot' : 'spots'} open`
            : project.status === 'CLOSED'
            ? 'Recruitment closed'
            : 'Completed'
        }
        title={project.title}
        actions={
          project.status === 'OPEN' ? (
            <button
              onClick={() => {
                setInterestSuccess(null);
                setInterestError(null);
                setInterestModalOpen(true);
              }}
              className="btn-primary"
            >
              <Send className="w-4 h-4" />
              <span>Express Interest</span>
            </button>
          ) : undefined
        }
      >
        <p className="mt-4 text-slate-700 leading-relaxed whitespace-pre-line max-w-3xl">{project.description}</p>
        <Facts
          className="mt-6"
          items={[
            { label: 'Skills needed', value: project.required_skills?.length ? project.required_skills.join(', ') : 'None specified' },
            { label: 'Roles', value: project.preferred_roles?.length ? project.preferred_roles.join(', ') : 'Flexible' },
            { label: 'Topics', value: project.domains?.length ? project.domains.join(', ') : null },
            { label: 'Led by', value: project.owner_name || null },
          ]}
        />
      </PageHeader>

      <div>
        {/* Current Team Members */}
        <div>
          <h2 className="section-title mb-3">Team ({project.members?.length || 0})</h2>

          <div className="flex flex-wrap gap-2">
            {project.members && project.members.length > 0 ? (
              project.members.map((m) => (
                <div
                  key={m.profile_id}
                  className="px-3 py-1.5 rounded-lg border border-slate-200 bg-slate-50 flex items-center gap-2"
                >
                  <div className="w-5 h-5 rounded-full bg-slate-800 text-white flex items-center justify-center font-semibold text-xs">
                    {m.display_name[0]}
                  </div>
                  <div className="flex flex-col">
                    <span className="text-sm font-semibold text-slate-800">{m.display_name}</span>
                    <span className="text-xs text-slate-400">
                      {m.role || 'Contributor'} • {m.programme}
                    </span>
                  </div>
                  {m.profile_id !== project.owner_id && canManage && (
                    <button
                      onClick={() => handleRemoveMember(m.profile_id, m.display_name, false)}
                      className="ml-1 p-1 text-slate-400 hover:text-rose-600"
                      title={`Remove ${m.display_name}`}
                      aria-label={`Remove ${m.display_name}`}
                    >
                      <UserMinus className="w-3.5 h-3.5" />
                    </button>
                  )}
                  {m.profile_id !== project.owner_id && !canManage && memberKeyFor(m.profile_id) !== null && (
                    <button
                      onClick={() => handleRemoveMember(m.profile_id, m.display_name, true)}
                      className="ml-1 px-1.5 py-0.5 rounded text-xs font-medium text-rose-700 hover:bg-rose-50 flex items-center gap-1"
                      title="Leave this team"
                    >
                      <LogOut className="w-3 h-3" /> Leave
                    </button>
                  )}
                </div>
              ))
            ) : (
              <span className="text-sm text-slate-400">Sole project initiator.</span>
            )}
          </div>
        </div>
      </div>

      {/* Explainable Candidate Recommendations */}
      {project.status === 'OPEN' && (
        <section>
          <h2 className="section-title">Suggested teammates</h2>
          <p className="mt-1 mb-3 text-sm text-slate-500">
            Ranked by matching skills, shared interests, role, availability and experience.
          </p>
          {candidates.length > 0 ? (
            <ul className="list">
              {candidates.map((cand) => (
                <li key={cand.profile_id}>
                  <Link to={`/profiles/${cand.profile_id}`} className="list-row flex items-start gap-4 py-4">
                    <span className="w-12 shrink-0 font-display text-lg font-semibold text-accent-700 text-right" title="Match score">
                      {Math.round(cand.overall_score)}%
                    </span>
                    <span className="flex-1 min-w-0">
                      <span className="block font-medium text-slate-900">
                        {cand.display_name}
                        <span className="font-normal text-slate-500">
                          {' '}· {cand.programme}, year {cand.academic_year} · {cand.availability}
                        </span>
                      </span>
                      <span className="block mt-1 text-sm text-slate-600">{cand.explanation}</span>
                      {cand.missing_skills_covered.length > 0 && (
                        <span className="block mt-1 text-sm text-emerald-800">
                          Brings skills you’re missing: {cand.missing_skills_covered.join(', ')}
                        </span>
                      )}
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-slate-500">No student profiles match this project’s skills and topics yet.</p>
          )}
        </section>
      )}

      {/* Project Owner Management Workspace */}
      <div className="panel">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-2">
            <h2 className="section-title">Manage this project</h2>
          </div>
          <div className="flex items-center gap-2">
            {canManage && (
              <button
                onClick={() => setEditMode((v) => !v)}
                className="btn-secondary text-sm py-1 px-2.5"
              >
                {editMode ? 'Cancel Edit' : 'Edit Project'}
              </button>
            )}
            {project.status === 'OPEN' && canManage && (
              <button
                onClick={handleCloseProject}
                className="btn-secondary text-sm py-1 px-2.5 text-amber-700 border-amber-200 hover:bg-amber-50"
              >
                Close Recruitment
              </button>
            )}
            {canManage && (
              <button
                onClick={handleDeleteProject}
                className="btn-secondary text-sm py-1 px-2.5 text-rose-700 border-rose-200 hover:bg-rose-50"
              >
                Delete
              </button>
            )}
          </div>
        </div>

        {editMode && canManage && (
          <form onSubmit={handleSaveProjectEdit} className="mb-5 p-4 rounded-xl bg-white border border-slate-200 space-y-3">
            <h3 className="eyebrow">Edit Project Details</h3>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="text-xs font-semibold text-slate-600 block mb-1">Title</label>
                <input type="text" required value={editTitle} onChange={(e) => setEditTitle(e.target.value)} className="input-field text-sm py-1.5" />
              </div>
              <div>
                <label className="text-xs font-semibold text-slate-600 block mb-1">Members Needed</label>
                <input type="number" min={0} max={10} value={editMembersNeeded} onChange={(e) => setEditMembersNeeded(parseInt(e.target.value) || 0)} className="input-field text-sm py-1.5" />
              </div>
            </div>
            <div>
              <label className="text-xs font-semibold text-slate-600 block mb-1">Description</label>
              <textarea rows={3} required value={editDescription} onChange={(e) => setEditDescription(e.target.value)} className="input-field text-sm py-1.5" />
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <div>
                <label className="text-xs font-semibold text-slate-600 block mb-1">Required Skills</label>
                <input type="text" value={editSkills} onChange={(e) => setEditSkills(e.target.value)} className="input-field text-sm py-1.5" />
              </div>
              <div>
                <label className="text-xs font-semibold text-slate-600 block mb-1">Domains</label>
                <input type="text" value={editDomains} onChange={(e) => setEditDomains(e.target.value)} className="input-field text-sm py-1.5" />
              </div>
              <div>
                <label className="text-xs font-semibold text-slate-600 block mb-1">Preferred Roles</label>
                <input type="text" value={editRoles} onChange={(e) => setEditRoles(e.target.value)} className="input-field text-sm py-1.5" />
              </div>
            </div>
            <div className="flex justify-end">
              <button type="submit" disabled={editSaving} className="btn-primary text-sm py-1.5 px-4">
                {editSaving ? 'Saving...' : 'Save Changes'}
              </button>
            </div>
          </form>
        )}

        {!canManage && (
          <p className="text-sm text-slate-500 mb-3">
            Started this project? Enter the project key you got when you posted it to review requests and manage the team.
          </p>
        )}

        {signedInOwner && (
          <p className="text-sm text-emerald-700 mb-2">
            Signed in as {user?.email}, the project owner. No key needed.
          </p>
        )}
        <div className={`flex gap-2 max-w-md ${signedInOwner ? 'hidden' : ''}`}>
          <input
            type="password"
            value={ownerKey}
            onChange={(e) => setOwnerKey(e.target.value)}
            placeholder="Project key"
            className="input-field text-sm py-1.5 font-mono"
          />
          <button
            onClick={() => loadInterests(ownerKey)}
            className="btn-primary text-sm py-1.5 px-3 flex-shrink-0"
          >
            Unlock
          </button>
        </div>

        {ownerError && <p className="text-sm text-rose-600 mt-2">{ownerError}</p>}

        {/* Incoming Applicants List */}
        {canManage && (
          <div className="mt-5 space-y-3">
            <h3 className="eyebrow">
              Collaboration Requests ({interestsList.filter((i) => i.status === 'PENDING').length} pending)
            </h3>

            {ownerLoading ? (
              <LoadingSpinner size="sm" message="Loading applicants..." />
            ) : interestsList.length > 0 ? (
              <div className="space-y-2.5">
                {interestsList.map((interest) => (
                  <div
                    key={interest.id}
                    className="p-3.5 rounded-lg bg-white border border-slate-200 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
                  >
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="text-sm font-semibold text-slate-900">
                          {interest.requester_name || 'Student Applicant'}
                        </span>
                        {interest.requester_programme && (
                          <Badge variant="default" size="sm">
                            {interest.requester_programme}
                          </Badge>
                        )}
                        <Badge
                          variant={
                            interest.status === 'APPROVED'
                              ? 'emerald'
                              : interest.status === 'REJECTED'
                              ? 'rose'
                              : interest.status === 'WITHDRAWN'
                              ? 'default'
                              : 'amber'
                          }
                          size="sm"
                        >
                          {interest.status}
                        </Badge>
                      </div>

                      {interest.proposed_role && (
                        <p className="text-sm text-slate-600 mt-1">
                          <strong>Proposed Role:</strong> {interest.proposed_role}
                        </p>
                      )}

                      {interest.message && (
                        <p className="text-sm text-slate-500 mt-0.5 italic">
                          "{interest.message}"
                        </p>
                      )}

                      {/* Revealed Contact Email upon approval */}
                      {interest.shared_contact_email && (
                        <div className="mt-2 inline-flex items-center gap-1.5 px-2.5 py-1 rounded bg-emerald-50 text-emerald-800 text-sm font-medium border border-emerald-200">
                          <Mail className="w-3.5 h-3.5" />
                          <span>Contact Email: {interest.shared_contact_email}</span>
                        </div>
                      )}
                    </div>

                    {interest.status === 'PENDING' && (
                      <div className="flex items-center gap-2 flex-shrink-0">
                        <button
                          onClick={() => handleRespond(interest.id, 'APPROVED')}
                          className="btn-primary text-sm py-1 px-2.5 bg-emerald-700 hover:bg-emerald-800"
                        >
                          Approve
                        </button>
                        <button
                          onClick={() => handleRespond(interest.id, 'REJECTED')}
                          className="btn-secondary text-sm py-1 px-2.5 text-rose-700 hover:bg-rose-50"
                        >
                          Reject
                        </button>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-sm text-slate-400">
                No students have expressed interest in this project yet.
              </p>
            )}
          </div>
        )}
      </div>

      {/* Express Interest Modal */}
      <Modal
        isOpen={interestModalOpen}
        onClose={() => setInterestModalOpen(false)}
        title="Express Collaboration Interest"
        subtitle={`Apply to collaborate on "${project.title}"`}
      >
        {interestSuccess ? (
          <div className="space-y-4 py-2">
            <div className="p-4 rounded-lg bg-emerald-50 border border-emerald-200 text-sm text-emerald-800 flex items-start gap-2.5">
              <CheckCircle2 className="w-4 h-4 text-emerald-600 flex-shrink-0 mt-0.5" />
              <span>{interestSuccess}</span>
            </div>
            <button
              onClick={() => setInterestModalOpen(false)}
              className="btn-secondary text-sm w-full py-2"
            >
              Close
            </button>
          </div>
        ) : (
          <form onSubmit={handleExpressInterest} className="space-y-4">
            <div>
              <label className="text-sm font-semibold text-slate-700 block mb-1">
                Your Profile ID <span className="text-rose-500">*</span>
              </label>
              {savedProfiles.length > 0 && (
                <div className="mb-2 flex flex-wrap gap-1.5">
                  {savedProfiles.map((sp) => (
                    <button
                      key={sp.entityId}
                      type="button"
                      onClick={() => setMyProfileId(sp.entityId)}
                      className={`px-2 py-1 rounded text-xs font-medium border ${
                        myProfileId === sp.entityId
                          ? 'bg-sky-50 border-sky-300 text-sky-800'
                          : 'bg-slate-50 border-slate-200 text-slate-600 hover:bg-slate-100'
                      }`}
                    >
                      {sp.title} ({sp.entityId})
                    </button>
                  ))}
                </div>
              )}
              <input
                type="text"
                required
                value={myProfileId}
                onChange={(e) => setMyProfileId(e.target.value)}
                placeholder="Enter your student profile ID (e.g. std_...)"
                className="input-field text-sm py-2 font-mono"
              />
              <span className="text-xs text-slate-400 mt-0.5 block">
                Don't have a profile yet?{' '}
                <Link to="/profiles/new" className="text-sky-600 hover:underline">
                  Create one here
                </Link>
                .
              </span>
            </div>

            {!savedMyProfileKey && !ownsProfile(myProfileId) && (
              <div>
                <label className="text-sm font-semibold text-slate-700 block mb-1">
                  Profile Ownership Key <span className="text-rose-500">*</span>
                </label>
                <input
                  type="password"
                  required
                  autoComplete="off"
                  value={myProfileKeyInput}
                  onChange={(e) => setMyProfileKeyInput(e.target.value)}
                  placeholder="Key you received when you created your profile"
                  className="input-field text-sm py-2 font-mono"
                />
                <span className="text-xs text-slate-400 mt-0.5 block">
                  Proves you're applying as yourself. Not needed for profiles saved in this browser.
                </span>
              </div>
            )}

            <div>
              <label className="text-sm font-semibold text-slate-700 block mb-1">
                Proposed Project Role
              </label>
              <input
                type="text"
                value={proposedRole}
                onChange={(e) => setProposedRole(e.target.value)}
                placeholder="e.g. Frontend Engineer, ML Researcher..."
                className="input-field text-sm py-2"
              />
            </div>

            <div>
              <label className="text-sm font-semibold text-slate-700 block mb-1">
                Brief Introduction / Note
              </label>
              <textarea
                rows={3}
                value={interestMessage}
                onChange={(e) => setInterestMessage(e.target.value)}
                placeholder="Describe your motivation and what skills you can contribute..."
                className="input-field text-sm py-2"
              />
            </div>

            <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 text-xs text-slate-500 leading-relaxed">
              <strong>Privacy Protection:</strong> Your institutional email is never disclosed
              until the project owner explicitly approves your interest request.
            </div>

            {interestError && <p className="text-sm text-rose-600">{interestError}</p>}

            <div className="flex items-center justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setInterestModalOpen(false)}
                className="btn-secondary text-sm py-1.5 px-3"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={interestSubmitting}
                className="btn-primary text-sm py-1.5 px-4 disabled:opacity-50"
              >
                {interestSubmitting ? 'Submitting...' : 'Submit Expression'}
              </button>
            </div>
          </form>
        )}
      </Modal>
    </div>
  );
};

export default ProjectDetailPage;
