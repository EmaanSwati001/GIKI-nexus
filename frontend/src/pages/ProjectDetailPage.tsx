import React, { useMemo, useState, useEffect } from 'react';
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
  getFypRules,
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
  ProjectType,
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
import {
  PROJECT_TYPES,
  PROJECT_TYPE_MAP,
  FYP_STAGES,
  HOSTING_UNITS,
} from '../components/teammates/projectCategories';
import TagAutocompleteInput from '../components/ui/TagAutocompleteInput';
import {
  SKILL_SUGGESTIONS,
  DOMAIN_SUGGESTIONS,
  ROLE_SUGGESTIONS,
  formatContributorMeta,
} from '../components/teammates/suggestions';

export const ProjectDetailPage: React.FC = () => {
  const { projectId } = useParams<{ projectId: string }>();
  const navigate = useNavigate();
  const { storedKeys, removeKey } = useSaved();
  const { ownsProfile, user, refresh } = useAuth();

  const [project, setProject] = useState<Project | null>(null);
  const [fypRules, setFypRules] = useState<any>(null);
  const [showHandbook, setShowHandbook] = useState(false);
  const [candidates, setCandidates] = useState<CandidateRecommendation[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Interest Modal
  const savedProfiles = storedKeys.filter((k) => k.entityType === 'profile');
  const availableProfiles = useMemo(() => {
    const map = new Map<string, { id: string; label: string; key: string }>();
    for (const p of user?.profiles || []) {
      map.set(p.id, { id: p.id, label: p.display_name, key: '' });
    }
    for (const k of savedProfiles) {
      const existing = map.get(k.entityId);
      map.set(k.entityId, {
        id: k.entityId,
        label: existing?.label || k.title,
        key: k.key,
      });
    }
    return Array.from(map.values());
  }, [user, savedProfiles]);

  const [interestModalOpen, setInterestModalOpen] = useState(false);
  const [myProfileId, setMyProfileId] = useState(availableProfiles[0]?.id || '');
  useEffect(() => {
    if (!myProfileId && availableProfiles.length > 0) {
      setMyProfileId(availableProfiles[0].id);
    }
  }, [availableProfiles, myProfileId]);

  const effectiveProfileId = myProfileId.trim() || (user ? 'auto' : '');
  const myProfileKey =
    availableProfiles.find((p) => p.id === effectiveProfileId)?.key || '';
  const [proposedRole, setProposedRole] = useState('');
  const [interestMessage, setInterestMessage] = useState('');
  const [interestEmail, setInterestEmail] = useState(user?.email || '');
  const [interestPhone, setInterestPhone] = useState('');
  useEffect(() => {
    if (user?.email && !interestEmail) setInterestEmail(user.email);
  }, [user, interestEmail]);
  const [interestSubmitting, setInterestSubmitting] = useState(false);
  const [interestSuccess, setInterestSuccess] = useState<string | null>(null);
  const [interestError, setInterestError] = useState<string | null>(null);

  // Owner Workspace (resolved via signed-in account or silent browser record)
  const ownerKey = storedKeys.find((k) => k.entityId === projectId)?.key || '';
  const [interestsList, setInterestsList] = useState<ProjectInterest[]>([]);
  const [ownerLoading, setOwnerLoading] = useState(false);
  const [ownerError, setOwnerError] = useState<string | null>(null);
  const [editMode, setEditMode] = useState(false);
  const [editType, setEditType] = useState<ProjectType>('GENERAL');
  const [editTitle, setEditTitle] = useState('');
  const [editDescription, setEditDescription] = useState('');
  const [editSkills, setEditSkills] = useState<string[]>([]);
  const [editDomains, setEditDomains] = useState<string[]>([]);
  const [editRoles, setEditRoles] = useState<string[]>([]);
  const [editMembersNeeded, setEditMembersNeeded] = useState(1);
  const [editHostingUnit, setEditHostingUnit] = useState('FCSE');
  const [editSupervisor, setEditSupervisor] = useState('');
  const [editCoSupervisor, setEditCoSupervisor] = useState('');
  const [editFypStage, setEditFypStage] = useState(FYP_STAGES[0]);
  const [editIsIdfyp, setEditIsIdfyp] = useState(false);
  const [editFourthApproved, setEditFourthApproved] = useState(false);
  const [editSaving, setEditSaving] = useState(false);

  const syncEditFields = (proj: Project) => {
    const det = proj.details || {};
    setEditType(proj.project_type || 'GENERAL');
    setEditTitle(proj.title);
    setEditDescription(proj.description);
    setEditSkills(proj.required_skills || []);
    setEditDomains(proj.domains || []);
    setEditRoles(proj.preferred_roles || []);
    setEditMembersNeeded(proj.additional_members_needed);
    setEditHostingUnit(det.hosting_unit || 'FCSE');
    setEditSupervisor(det.supervisor_name || '');
    setEditCoSupervisor(det.co_supervisor_name || '');
    setEditFypStage(det.fyp_stage || FYP_STAGES[0]);
    setEditIsIdfyp(Boolean(det.is_idfyp));
    setEditFourthApproved(Boolean(det.fourth_member_approved));
  };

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
        syncEditFields(proj);
        if (proj.project_type === 'FYP') {
          getFypRules().then(setFypRules).catch(() => null);
        }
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
    if (!projectId || !effectiveProfileId) return;

    setInterestSubmitting(true);
    setInterestError(null);
    try {
      await expressInterest(projectId, {
        profile_id: effectiveProfileId,
        proposed_role: proposedRole.trim() || undefined,
        message: interestMessage.trim() || undefined,
        contact_email: interestEmail.trim() || undefined,
        contact_phone: interestPhone.trim() || undefined,
      }, myProfileKey);
      if (effectiveProfileId === 'auto') {
        await refresh();
      }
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
    const nextDetails =
      editType === 'FYP'
        ? {
            ...(project?.details || {}),
            hosting_unit: editHostingUnit,
            supervisor_name: editSupervisor.trim() || undefined,
            co_supervisor_name: editCoSupervisor.trim() || undefined,
            fyp_stage: editFypStage,
            is_idfyp: editIsIdfyp,
            fourth_member_approved: editFourthApproved,
          }
        : project?.details || {};

    try {
      const updated = await updateProject(
        projectId,
        {
          project_type: editType,
          details: nextDetails,
          title: editTitle.trim(),
          description: editDescription.trim(),
          required_skills: editSkills,
          domains: editDomains,
          preferred_roles: editRoles,
          additional_members_needed: editMembersNeeded,
        },
        ownerKey.trim()
      );
      setProject(updated);
      syncEditFields(updated);
      setEditMode(false);
      if (updated.project_type === 'FYP' && !fypRules) {
        getFypRules().then(setFypRules).catch(() => null);
      }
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

  const typeMeta = PROJECT_TYPE_MAP[project.project_type || 'GENERAL'] || PROJECT_TYPE_MAP.GENERAL;
  const det = project.details || {};
  const categoryFacts: { label: string; value: string | null }[] = [];
  if (project.project_type === 'FYP') {
    categoryFacts.push({ label: 'Category', value: det.is_idfyp ? 'Inter-Disciplinary FYP (IDFYP)' : 'Final Year Design Project (6 Cr)' });
    if (det.hosting_unit) categoryFacts.push({ label: 'Hosting Unit', value: det.hosting_unit });
    if (det.supervisor_name) categoryFacts.push({ label: 'Supervisor', value: det.supervisor_name });
    if (det.co_supervisor_name) categoryFacts.push({ label: 'Co-supervisor', value: det.co_supervisor_name });
    if (det.fyp_stage) categoryFacts.push({ label: 'Stage', value: det.fyp_stage });
  } else if (project.project_type === 'RESEARCH') {
    categoryFacts.push({ label: 'Category', value: 'Research Project' });
    if (det.faculty_advisor) categoryFacts.push({ label: 'Faculty Advisor', value: det.faculty_advisor });
    if (det.research_domain) categoryFacts.push({ label: 'Research Focus', value: det.research_domain });
    if (det.target_venue) categoryFacts.push({ label: 'Target Venue', value: det.target_venue });
  } else if (project.project_type === 'HACKATHON') {
    categoryFacts.push({ label: 'Category', value: 'Hackathon / Competition' });
    if (det.event_name) categoryFacts.push({ label: 'Event', value: det.event_name });
    if (det.event_date_or_deadline) categoryFacts.push({ label: 'Deadline', value: det.event_date_or_deadline });
    if (det.format) categoryFacts.push({ label: 'Format', value: det.format });
    if (det.prize_or_track) categoryFacts.push({ label: 'Track', value: det.prize_or_track });
  } else if (project.project_type === 'COURSE') {
    categoryFacts.push({ label: 'Category', value: 'Course Project' });
    if (det.course_code) categoryFacts.push({ label: 'Course', value: det.course_code });
    if (det.semester) categoryFacts.push({ label: 'Semester', value: det.semester });
  } else {
    categoryFacts.push({ label: 'Category', value: 'General Project' });
    if (det.goal) categoryFacts.push({ label: 'Goal', value: det.goal });
    if (det.commitment_level) categoryFacts.push({ label: 'Commitment', value: det.commitment_level });
  }

  return (
    <div className="space-y-8 max-w-5xl">
      <PageHeader
        back={{ to: '/projects', label: 'Teammates' }}
        eyebrow={
          project.status === 'OPEN'
            ? `${det.is_idfyp && project.project_type === 'FYP' ? 'IDFYP' : typeMeta.shortLabel} · Recruiting · ${project.additional_members_needed} ${project.additional_members_needed === 1 ? 'spot' : 'spots'} open`
            : project.status === 'CLOSED'
            ? `${typeMeta.shortLabel} · Recruitment closed`
            : `${typeMeta.shortLabel} · Completed`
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
        <div className="mt-2 flex flex-wrap gap-2">
          <Badge variant={typeMeta.badgeVariant}>
            {project.project_type === 'FYP' && det.is_idfyp ? 'IDFYP (Inter-Disciplinary FYP)' : typeMeta.label}
          </Badge>
          {project.project_type === 'FYP' && project.fyp_compliance && (
            <Badge
              variant={
                project.fyp_compliance.overall_status === 'compliant'
                  ? 'emerald'
                  : project.fyp_compliance.overall_status === 'non_compliant'
                  ? 'rose'
                  : 'amber'
              }
            >
              {project.fyp_compliance.overall_status === 'compliant'
                ? 'FYP Rules: Compliant'
                : project.fyp_compliance.overall_status === 'non_compliant'
                ? 'FYP Rules: Action Required'
                : 'FYP Rules: Needs Details'}
            </Badge>
          )}
        </div>
        <p className="mt-4 text-slate-700 leading-relaxed whitespace-pre-line max-w-3xl">{project.description}</p>
        <Facts
          className="mt-6"
          items={[
            ...categoryFacts,
            { label: 'Skills needed', value: project.required_skills?.length ? project.required_skills.join(', ') : 'None specified' },
            { label: 'Roles', value: project.preferred_roles?.length ? project.preferred_roles.join(', ') : 'Flexible' },
            { label: 'Topics', value: project.domains?.length ? project.domains.join(', ') : null },
            { label: 'Led by', value: project.owner_name || null },
          ]}
        />
      </PageHeader>

      {/* FYP Handbook Compliance & Guidelines Panel */}
      {project.project_type === 'FYP' && (
        <section className="panel space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="section-title">GIKI FYP Handbook Compliance</h2>
              <p className="text-xs text-slate-500 mt-0.5">
                Checked against FCSE Final Year Design Project Handbook (6 Cr · 7th &amp; 8th Semesters · &lt;19% Similarity).
              </p>
            </div>
            <button
              type="button"
              onClick={() => setShowHandbook((v) => !v)}
              className="btn-secondary text-xs py-1.5 px-3"
            >
              {showHandbook ? 'Hide Handbook Rubric & Rules' : 'View FYP Rubric, Weights & Poster Rules'}
            </button>
          </div>

          {project.fyp_compliance && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5">
              {project.fyp_compliance.checks.map((chk) => (
                <div
                  key={chk.key}
                  className={`p-3 rounded-lg border text-sm ${
                    chk.status === 'pass'
                      ? 'bg-emerald-50/50 border-emerald-200'
                      : chk.status === 'fail'
                      ? 'bg-rose-50/70 border-rose-200'
                      : 'bg-amber-50/60 border-amber-200'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-semibold text-slate-900 text-xs">{chk.label}</span>
                    <Badge
                      size="sm"
                      variant={chk.status === 'pass' ? 'emerald' : chk.status === 'fail' ? 'rose' : 'amber'}
                    >
                      {chk.status === 'pass' ? 'OK' : chk.status === 'fail' ? 'Blocked' : 'Pending'}
                    </Badge>
                  </div>
                  <p className="text-xs text-slate-600 mt-1">{chk.detail}</p>
                </div>
              ))}
            </div>
          )}

          {(det.cep_attributes?.length > 0 || det.sdg_goals?.length > 0) && (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-2 border-t border-slate-100 text-xs">
              {det.cep_attributes?.length > 0 && (
                <div>
                  <span className="font-semibold text-slate-700 block mb-1">Mapped CEP Attributes</span>
                  <ul className="list-disc pl-4 space-y-0.5 text-slate-600">
                    {det.cep_attributes.map((a: string) => (
                      <li key={a}>{a}</li>
                    ))}
                  </ul>
                </div>
              )}
              {det.sdg_goals?.length > 0 && (
                <div>
                  <span className="font-semibold text-slate-700 block mb-1">Mapped UN SDGs (Annex A)</span>
                  <div className="flex flex-wrap gap-1">
                    {det.sdg_goals.map((s: string) => (
                      <Badge key={s} size="sm" variant="teal">{s}</Badge>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}

          {showHandbook && fypRules && (
            <div className="pt-4 border-t border-slate-200 space-y-4 text-xs text-slate-700">
              <div>
                <h3 className="font-semibold text-slate-900 mb-2">Assessment Breakdown (Table 1 &amp; Annex B)</h3>
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2">
                  {(fypRules.assessments || []).map((a: any) => (
                    <div key={a.title} className="p-2.5 rounded-lg bg-slate-50 border border-slate-200">
                      <div className="font-semibold text-slate-900">{a.stage}: {a.title} ({a.weight_pct}%)</div>
                      <div className="text-slate-600 mt-0.5">{a.deliverable}</div>
                      <div className="text-slate-400 mt-0.5">{(a.plos || []).join(', ')}</div>
                    </div>
                  ))}
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <h3 className="font-semibold text-slate-900 mb-1">Evaluation &amp; Presentation Rules</h3>
                  <ul className="list-disc pl-4 space-y-1 text-slate-600">
                    <li>15 min presentation (first 10 min uninterrupted) + 10 min Q&amp;A + optional 2 min supervisor clarification.</li>
                    <li>Evaluator weights: Supervisor 25%, Co-supervisor 15% (if on panel), remaining 60% (or 75%) split equally across panel examiners.</li>
                    <li>{fypRules.plagiarism_rule}</li>
                  </ul>
                </div>
                <div>
                  <h3 className="font-semibold text-slate-900 mb-1">Poster Guidelines (Annex E)</h3>
                  <ul className="list-disc pl-4 space-y-1 text-slate-600">
                    {(fypRules.poster_guidelines || []).map((g: string) => (
                      <li key={g}>{g}</li>
                    ))}
                  </ul>
                </div>
              </div>
            </div>
          )}
        </section>
      )}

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
                          {' '}· {formatContributorMeta(cand.contributor_role, cand.programme, cand.academic_year)} · {cand.availability}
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
            <p className="text-sm text-slate-500">No contributor profiles match this project’s skills and topics yet.</p>
          )}
        </section>
      )}

      {/* Project Owner Management Workspace (only shown to the project owner) */}
      {canManage && (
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
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <div>
                <label className="text-xs font-semibold text-slate-600 block mb-1">Category</label>
                <select value={editType} onChange={(e) => setEditType(e.target.value as ProjectType)} className="input-field text-sm py-1.5 bg-white">
                  {PROJECT_TYPES.map((pt) => (
                    <option key={pt.value} value={pt.value}>{pt.shortLabel}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="text-xs font-semibold text-slate-600 block mb-1">Title</label>
                <input type="text" required value={editTitle} onChange={(e) => setEditTitle(e.target.value)} className="input-field text-sm py-1.5" />
              </div>
              <div>
                <label className="text-xs font-semibold text-slate-600 block mb-1">Members Needed</label>
                <input type="number" min={0} max={editType === 'FYP' ? 3 : 10} value={editMembersNeeded} onChange={(e) => setEditMembersNeeded(parseInt(e.target.value) || 0)} className="input-field text-sm py-1.5" />
              </div>
            </div>
            {editType === 'FYP' && (
              <div className="p-3 rounded-lg bg-sky-50/50 border border-sky-200 space-y-2.5">
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5">
                  <div>
                    <label className="text-xs font-semibold text-slate-600 block mb-1">Hosting Unit</label>
                    <select value={editHostingUnit} onChange={(e) => setEditHostingUnit(e.target.value)} className="input-field text-sm py-1.5 bg-white">
                      {HOSTING_UNITS.map((u) => (
                        <option key={u} value={u}>{u}</option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="text-xs font-semibold text-slate-600 block mb-1">Supervisor</label>
                    <input type="text" value={editSupervisor} onChange={(e) => setEditSupervisor(e.target.value)} className="input-field text-sm py-1.5 bg-white" />
                  </div>
                  <div>
                    <label className="text-xs font-semibold text-slate-600 block mb-1">Co-supervisor</label>
                    <input type="text" value={editCoSupervisor} onChange={(e) => setEditCoSupervisor(e.target.value)} className="input-field text-sm py-1.5 bg-white" />
                  </div>
                  <div>
                    <label className="text-xs font-semibold text-slate-600 block mb-1">FYP Stage</label>
                    <select value={editFypStage} onChange={(e) => setEditFypStage(e.target.value)} className="input-field text-sm py-1.5 bg-white">
                      {FYP_STAGES.map((st) => (
                        <option key={st} value={st}>{st}</option>
                      ))}
                    </select>
                  </div>
                </div>
                <div className="flex flex-wrap gap-4 text-xs text-slate-700">
                  <label className="flex items-center gap-1.5 cursor-pointer">
                    <input type="checkbox" checked={editIsIdfyp} onChange={(e) => setEditIsIdfyp(e.target.checked)} />
                    <span>Inter-Disciplinary FYP (IDFYP)</span>
                  </label>
                  <label className="flex items-center gap-1.5 cursor-pointer">
                    <input type="checkbox" checked={editFourthApproved} onChange={(e) => setEditFourthApproved(e.target.checked)} />
                    <span>FYP Coordinator approved 4th member</span>
                  </label>
                </div>
              </div>
            )}
            <div>
              <label className="text-xs font-semibold text-slate-600 block mb-1">Description</label>
              <textarea rows={3} required value={editDescription} onChange={(e) => setEditDescription(e.target.value)} className="input-field text-sm py-1.5" />
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <div>
                <label className="text-xs font-semibold text-slate-600 block mb-1">Required Skills</label>
                <TagAutocompleteInput
                  value={editSkills}
                  onChange={setEditSkills}
                  suggestions={SKILL_SUGGESTIONS}
                  compact
                  ariaLabel="Required Skills"
                />
              </div>
              <div>
                <label className="text-xs font-semibold text-slate-600 block mb-1">Domains</label>
                <TagAutocompleteInput
                  value={editDomains}
                  onChange={setEditDomains}
                  suggestions={DOMAIN_SUGGESTIONS}
                  compact
                  ariaLabel="Domains"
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
            </div>
            <div className="flex justify-end">
              <button type="submit" disabled={editSaving} className="btn-primary text-sm py-1.5 px-4">
                {editSaving ? 'Saving...' : 'Save Changes'}
              </button>
            </div>
          </form>
        )}

        {!canManage && (
          <p className="text-sm text-slate-500">
            {user ? (
              'Only the project lead can edit this project or review collaboration requests.'
            ) : (
              <>
                Project owner?{' '}
                <Link to="/login" className="text-accent-700 hover:underline font-medium">
                  Log in with your account
                </Link>{' '}
                to review requests and manage the team.
              </>
            )}
          </p>
        )}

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

                      {/* Submitted or revealed Email (Outlook/Mail) & WhatsApp contact */}
                      {(interest.shared_contact_email || interest.contact_email || interest.shared_contact_phone || interest.contact_phone) && (
                        <div className="mt-2.5 pt-2 border-t border-slate-100 flex flex-wrap items-center gap-2">
                          <span className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                            Reach out:
                          </span>
                          {(interest.shared_contact_email || interest.contact_email) && (
                            <a
                              href={`mailto:${interest.shared_contact_email || interest.contact_email}?subject=${encodeURIComponent(`GIKI Nexus Collaboration: ${project.title}`)}`}
                              className="inline-flex items-center gap-1.5 px-3 py-1 rounded-md bg-accent-50 hover:bg-accent-100 text-accent-800 text-xs font-semibold border border-accent-300 shadow-sm transition-colors"
                              title="Open in Outlook / default email app"
                            >
                              <Mail className="w-3.5 h-3.5" />
                              <span>Email: {interest.shared_contact_email || interest.contact_email}</span>
                            </a>
                          )}
                          {(interest.shared_contact_phone || interest.contact_phone) && (() => {
                            const rawPhone = interest.shared_contact_phone || interest.contact_phone || '';
                            let digits = rawPhone.replace(/\D/g, '');
                            if (digits.startsWith('0') && digits.length === 11) {
                              digits = '92' + digits.slice(1);
                            }
                            return (
                              <a
                                href={`https://wa.me/${digits}?text=${encodeURIComponent(`Hi! Reaching out regarding "${project.title}" on GIKI Nexus.`)}`}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="inline-flex items-center gap-1.5 px-3 py-1 rounded-md bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold shadow-sm transition-colors"
                                title="Chat directly on WhatsApp"
                              >
                                <span>WhatsApp: {rawPhone}</span>
                              </a>
                            );
                          })()}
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
                No contributors have expressed interest in this project yet.
              </p>
            )}
          </div>
        )}
      </div>
      )}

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
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
              {availableProfiles.length > 0 ? (
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-slate-700">Applying as</span>
                  <select
                    value={myProfileId}
                    onChange={(e) => setMyProfileId(e.target.value)}
                    aria-label="Applicant profile"
                    className="input-field py-1.5 px-2.5 text-xs bg-white w-auto"
                  >
                    {availableProfiles.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.label}
                      </option>
                    ))}
                  </select>
                </div>
              ) : user ? (
                <p className="text-xs text-slate-700">
                  Applying as <strong className="text-slate-900">{user.name || user.email}</strong>
                </p>
              ) : (
                <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-600">
                  <span>Log in or create a contributor profile first to apply.</span>
                  <div className="flex items-center gap-2 shrink-0">
                    <Link
                      to="/login"
                      onClick={() => setInterestModalOpen(false)}
                      className="font-medium text-accent-700 hover:underline"
                    >
                      Log in
                    </Link>
                    <span>·</span>
                    <Link
                      to="/profiles/new"
                      onClick={() => setInterestModalOpen(false)}
                      className="font-medium text-accent-700 hover:underline"
                    >
                      Create profile
                    </Link>
                  </div>
                </div>
              )}
            </div>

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

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="text-sm font-semibold text-slate-700 block mb-1">
                  Contact Email <span className="font-normal text-slate-400">(optional)</span>
                </label>
                <input
                  type="email"
                  value={interestEmail}
                  onChange={(e) => setInterestEmail(e.target.value)}
                  placeholder="you@giki.edu.pk"
                  className="input-field text-sm py-2"
                />
              </div>
              <div>
                <label className="text-sm font-semibold text-slate-700 block mb-1">
                  WhatsApp / Phone <span className="font-normal text-slate-400">(optional)</span>
                </label>
                <input
                  type="tel"
                  value={interestPhone}
                  onChange={(e) => setInterestPhone(e.target.value)}
                  placeholder="+92 300 1234567"
                  className="input-field text-sm py-2"
                />
              </div>
            </div>

            <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 text-xs text-slate-500 leading-relaxed">
              <strong>Privacy Protection:</strong> Any contact email or WhatsApp number you enter
              above is shared only with the project owner for review, and opens directly in Outlook/Mail
              or WhatsApp once connected.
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
                disabled={interestSubmitting || !effectiveProfileId}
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
