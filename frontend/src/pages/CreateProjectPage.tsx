import React, { useEffect, useMemo, useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import {
  ArrowLeft,
  Briefcase,
  ShieldAlert,
  CheckCircle2,
  Users,
} from 'lucide-react';
import { createProject } from '../services/api';
import { useSaved } from '../context/SavedContext';
import { PageHeader } from '../components/ui/Page';
import { useAuth } from '../context/AuthContext';
import {
  PROJECT_TYPES,
  HOSTING_UNITS,
  FYP_STAGES,
  CEP_ATTRIBUTES,
  UN_SDGS,
} from '../components/teammates/projectCategories';
import type { ProjectType } from '../types';
import TagAutocompleteInput from '../components/ui/TagAutocompleteInput';
import {
  SKILL_SUGGESTIONS,
  DOMAIN_SUGGESTIONS,
  ROLE_SUGGESTIONS,
} from '../components/teammates/suggestions';

export const CreateProjectPage: React.FC = () => {
  const navigate = useNavigate();
  const { storedKeys, saveKey } = useSaved();
  const { user, refresh } = useAuth();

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

  const [ownerId, setOwnerId] = useState(availableProfiles[0]?.id || '');
  useEffect(() => {
    if (!ownerId && availableProfiles.length > 0) {
      setOwnerId(availableProfiles[0].id);
    }
  }, [availableProfiles, ownerId]);

  const effectiveOwnerId = ownerId.trim() || (user ? 'auto' : '');
  const ownerProfileKey =
    availableProfiles.find((p) => p.id === effectiveOwnerId)?.key || '';

  const [projectType, setProjectType] = useState<ProjectType>('GENERAL');
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [domains, setDomains] = useState<string[]>([]);
  const [skills, setSkills] = useState<string[]>([]);
  const [roles, setRoles] = useState<string[]>([]);
  const [membersNeeded, setMembersNeeded] = useState<number>(2);

  // FYP-specific fields (GIKI FCSE FYP Handbook)
  const [hostingUnit, setHostingUnit] = useState('FCSE');
  const [isIdfyp, setIsIdfyp] = useState(false);
  const [supervisorName, setSupervisorName] = useState('');
  const [coSupervisorName, setCoSupervisorName] = useState('');
  const [fypStage, setFypStage] = useState(FYP_STAGES[0]);
  const [fourthMemberApproved, setFourthMemberApproved] = useState(false);
  const [cepAttributes, setCepAttributes] = useState<string[]>([]);
  const [sdgGoals, setSdgGoals] = useState<string[]>([]);

  // Research / Hackathon / Course / General fields
  const [facultyAdvisor, setFacultyAdvisor] = useState('');
  const [researchDomain, setResearchDomain] = useState('');
  const [targetVenue, setTargetVenue] = useState('');
  const [eventName, setEventName] = useState('');
  const [eventDeadline, setEventDeadline] = useState('');
  const [eventFormat, setEventFormat] = useState('In-Person');
  const [prizeTrack, setPrizeTrack] = useState('');
  const [courseCode, setCourseCode] = useState('');
  const [courseSemester, setCourseSemester] = useState('');
  const [generalGoal, setGeneralGoal] = useState('');
  const [commitmentLevel, setCommitmentLevel] = useState('');

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [createdProject, setCreatedProject] = useState<{
    id: string;
    title: string;
  } | null>(null);

  const toggleItem = (list: string[], setList: React.Dispatch<React.SetStateAction<string[]>>, item: string) => {
    setList((prev) => (prev.includes(item) ? prev.filter((x) => x !== item) : [...prev, item]));
  };

  const buildDetails = (): Record<string, any> => {
    switch (projectType) {
      case 'FYP':
        return {
          hosting_unit: hostingUnit,
          is_idfyp: isIdfyp,
          supervisor_name: supervisorName.trim() || undefined,
          co_supervisor_name: coSupervisorName.trim() || undefined,
          fyp_stage: fypStage,
          fourth_member_approved: fourthMemberApproved,
          cep_attributes: cepAttributes,
          sdg_goals: sdgGoals,
        };
      case 'RESEARCH':
        return {
          faculty_advisor: facultyAdvisor.trim() || undefined,
          research_domain: researchDomain.trim() || undefined,
          target_venue: targetVenue.trim() || undefined,
        };
      case 'HACKATHON':
        return {
          event_name: eventName.trim() || undefined,
          event_date_or_deadline: eventDeadline.trim() || undefined,
          format: eventFormat,
          prize_or_track: prizeTrack.trim() || undefined,
        };
      case 'COURSE':
        return {
          course_code: courseCode.trim().toUpperCase() || undefined,
          semester: courseSemester.trim() || undefined,
        };
      default:
        return {
          goal: generalGoal.trim() || undefined,
          commitment_level: commitmentLevel.trim() || undefined,
        };
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!effectiveOwnerId) return;
    setSubmitting(true);
    setError(null);

    try {
      const payload = {
        owner_id: effectiveOwnerId,
        title: title.trim(),
        description: description.trim(),
        project_type: projectType,
        details: buildDetails(),
        domains,
        required_skills: skills,
        preferred_roles: roles,
        additional_members_needed: membersNeeded,
      };

      const result = await createProject(payload, ownerProfileKey);
      setCreatedProject({
        id: result.id,
        title: result.title,
      });

      // Silently store fallback key in browser storage for non-signed-in sessions
      saveKey({
        entityId: result.id,
        entityType: 'project',
        title: result.title,
        key: result.ownership_key,
        createdAt: new Date().toISOString(),
      });
      if (effectiveOwnerId === 'auto') {
        await refresh();
      }
    } catch (err: any) {
      setError(err.message || 'Failed to create recruitment project');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6 max-w-3xl pb-12">
      <PageHeader
        back={{ to: '/projects', label: 'Teammates' }}
        title="Post a project"
        description="Describe your FYP, research, hackathon, course, or side project and the skills or collaborators you're looking for."
      />

      {/* Clean Success View */}
      {createdProject ? (
        <div className="panel border-emerald-300 space-y-5">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-full bg-emerald-100 text-emerald-600 flex items-center justify-center flex-shrink-0">
              <CheckCircle2 className="w-6 h-6" />
            </div>
            <div>
              <h2 className="text-lg font-semibold text-slate-900">Project Published!</h2>
              <p className="text-sm text-slate-500">
                {createdProject.title} is now live and accepting collaborators.
              </p>
            </div>
          </div>

          <p className="text-sm text-slate-600 leading-relaxed">
            {user
              ? 'You can review join requests, edit details, and manage team members anytime from the project page while signed in.'
              : 'Your project is live and remembered in this browser. Log in or sign up anytime to manage it across devices.'}
          </p>

          <div className="flex flex-wrap items-center justify-end gap-2.5 pt-2">
            <Link to="/feed" className="btn-secondary text-sm py-2 px-4">
              Share on Project Feed
            </Link>
            <Link to={`/projects/${createdProject.id}`} className="btn-primary text-sm py-2 px-4">
              View Project Workspace
            </Link>
          </div>
        </div>
      ) : (
        /* Form View */
        <form onSubmit={handleSubmit} className="panel space-y-6">
          <div className="space-y-4">
            <div className="rounded-lg border border-slate-200 bg-slate-50/70 p-3.5">
              {availableProfiles.length > 0 ? (
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-sm font-medium text-slate-700">Publishing as</span>
                  <select
                    value={ownerId}
                    onChange={(e) => setOwnerId(e.target.value)}
                    aria-label="Publishing profile"
                    className="input-field py-1.5 px-3 text-sm bg-white w-auto"
                  >
                    {availableProfiles.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.label}
                      </option>
                    ))}
                  </select>
                </div>
              ) : user ? (
                <p className="text-sm text-slate-700">
                  Publishing as <strong className="text-slate-900">{user.name || user.email}</strong> (linked to your account)
                </p>
              ) : (
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <p className="text-xs text-slate-600">
                    Log in or create a contributor profile to publish a project.
                  </p>
                  <div className="flex items-center gap-2">
                    <Link to="/login" className="btn-secondary text-xs py-1.5 px-3">
                      Log in
                    </Link>
                    <Link to="/profiles/new" className="btn-primary text-xs py-1.5 px-3">
                      Create Profile
                    </Link>
                  </div>
                </div>
              )}
            </div>

            <div>
              <label className="text-sm font-semibold text-slate-700 block mb-2">
                Project Category <span className="text-rose-500">*</span>
              </label>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2">
                {PROJECT_TYPES.map((pt) => {
                  const active = projectType === pt.value;
                  return (
                    <button
                      key={pt.value}
                      type="button"
                      onClick={() => {
                        setProjectType(pt.value);
                        if (pt.value === 'FYP' && membersNeeded > 3) {
                          setMembersNeeded(2);
                        }
                      }}
                      className={`p-3 rounded-lg border text-left transition-colors ${
                        active
                          ? 'bg-accent-50 border-accent-600 ring-1 ring-accent-600'
                          : 'bg-white border-slate-200 hover:bg-slate-50'
                      }`}
                    >
                      <span className="block text-sm font-semibold text-slate-900">{pt.shortLabel}</span>
                      <span className="block text-xs text-slate-500 mt-0.5 leading-snug">{pt.description}</span>
                    </button>
                  );
                })}
              </div>
            </div>

            <div>
              <label className="text-sm font-semibold text-slate-700 block mb-1">
                Project Title <span className="text-rose-500">*</span>
              </label>
              <input
                type="text"
                required
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g. Autonomous Campus Delivery Rover"
                className="input-field text-sm py-2"
              />
            </div>

            <div>
              <label className="text-sm font-semibold text-slate-700 block mb-1">
                Project Description & Goals <span className="text-rose-500">*</span>
              </label>
              <textarea
                required
                rows={4}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Describe the problem, technologies used, planned milestones, and what your team aims to achieve..."
                className="input-field text-sm py-2"
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="text-sm font-semibold text-slate-700 block mb-1">
                  Domains / Fields
                </label>
                <TagAutocompleteInput
                  value={domains}
                  onChange={setDomains}
                  suggestions={DOMAIN_SUGGESTIONS}
                  placeholder="Robotics, Embedded Systems, Computer Vision..."
                  ariaLabel="Domains / Fields"
                />
              </div>

              <div>
                <label className="text-sm font-semibold text-slate-700 block mb-1">
                  Additional Teammates Needed <span className="text-rose-500">*</span>
                </label>
                <input
                  type="number"
                  required
                  min={1}
                  max={projectType === 'FYP' ? 3 : 10}
                  value={membersNeeded}
                  onChange={(e) => setMembersNeeded(parseInt(e.target.value) || 1)}
                  className="input-field text-sm py-2"
                />
                {projectType === 'FYP' && (
                  <span className="text-xs text-slate-500 mt-1 block">
                    GIKI FYP Handbook: standard max 3 members (1 + up to 2 teammates). A 4th member requires FYP Coordinator approval.
                  </span>
                )}
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="text-sm font-semibold text-slate-700 block mb-1">
                  Required Technical Skills
                </label>
                <TagAutocompleteInput
                  value={skills}
                  onChange={setSkills}
                  suggestions={SKILL_SUGGESTIONS}
                  placeholder="ROS2, C++, PyTorch, PCB Design..."
                  ariaLabel="Required Technical Skills"
                />
              </div>

              <div>
                <label className="text-sm font-semibold text-slate-700 block mb-1">
                  Preferred Team Roles
                </label>
                <TagAutocompleteInput
                  value={roles}
                  onChange={setRoles}
                  suggestions={ROLE_SUGGESTIONS}
                  placeholder="Hardware Lead, Perception Engineer..."
                  ariaLabel="Preferred Team Roles"
                />
              </div>
            </div>

            {/* Category-Specific Section */}
            {projectType === 'FYP' && (
              <div className="p-4 rounded-xl border border-sky-200 bg-sky-50/50 space-y-4">
                <div>
                  <h3 className="text-sm font-semibold text-slate-900">GIKI FYP Handbook Details</h3>
                  <p className="text-xs text-slate-600 mt-0.5">
                    6 credit hours across 7th &amp; 8th semesters (register within first 2 weeks of 6th semester). Reports must have &lt;19% similarity index.
                  </p>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div>
                    <label className="text-xs font-semibold text-slate-700 block mb-1">Hosting Faculty / Department</label>
                    <select
                      value={hostingUnit}
                      onChange={(e) => setHostingUnit(e.target.value)}
                      className="input-field text-sm py-2 bg-white"
                    >
                      {HOSTING_UNITS.map((u) => (
                        <option key={u} value={u}>{u}</option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="text-xs font-semibold text-slate-700 block mb-1">Current FYP Stage</label>
                    <select
                      value={fypStage}
                      onChange={(e) => setFypStage(e.target.value)}
                      className="input-field text-sm py-2 bg-white"
                    >
                      {FYP_STAGES.map((st) => (
                        <option key={st} value={st}>{st}</option>
                      ))}
                    </select>
                  </div>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div>
                    <label className="text-xs font-semibold text-slate-700 block mb-1">Supervisor (GIKI Faculty)</label>
                    <input
                      type="text"
                      value={supervisorName}
                      onChange={(e) => setSupervisorName(e.target.value)}
                      placeholder="e.g. Dr. Ambreen Nazir"
                      className="input-field text-sm py-2 bg-white"
                    />
                  </div>
                  <div>
                    <label className="text-xs font-semibold text-slate-700 block mb-1">Co-supervisor (optional / IDFYP)</label>
                    <input
                      type="text"
                      value={coSupervisorName}
                      onChange={(e) => setCoSupervisorName(e.target.value)}
                      placeholder="e.g. Dr. Zaiwar Ali (FEE)"
                      className="input-field text-sm py-2 bg-white"
                    />
                  </div>
                </div>

                <div className="space-y-2">
                  <label className="flex items-start gap-2 text-xs text-slate-700 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={isIdfyp}
                      onChange={(e) => setIsIdfyp(e.target.checked)}
                      className="mt-0.5 rounded border-slate-300"
                    />
                    <span>
                      <strong>Inter-Disciplinary FYP (IDFYP):</strong> Involves students/co-supervisors from another GIKI department (requires Dean/HoD endorsements; 50% primary &amp; co-supervisor assessment).
                    </span>
                  </label>

                  {membersNeeded >= 3 && (
                    <label className="flex items-start gap-2 text-xs text-amber-900 bg-amber-50 border border-amber-200 rounded-lg p-2.5 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={fourthMemberApproved}
                        onChange={(e) => setFourthMemberApproved(e.target.checked)}
                        className="mt-0.5 rounded border-amber-400"
                      />
                      <span>
                        <strong>4th Member Approval (Annex A):</strong> Total team size will be 4. Confirm prior approval from the FYP Coordinator.
                      </span>
                    </label>
                  )}
                </div>

                <div>
                  <label className="text-xs font-semibold text-slate-700 block mb-1.5">
                    Complex Engineering / Computing Problem (CEP) Attributes
                  </label>
                  <div className="flex flex-wrap gap-1.5">
                    {CEP_ATTRIBUTES.map((attr) => {
                      const selected = cepAttributes.includes(attr);
                      return (
                        <button
                          key={attr}
                          type="button"
                          onClick={() => toggleItem(cepAttributes, setCepAttributes, attr)}
                          className={`px-2.5 py-1 rounded-md text-xs border text-left transition-colors ${
                            selected
                              ? 'bg-sky-700 text-white border-sky-700'
                              : 'bg-white text-slate-600 border-slate-200 hover:bg-slate-50'
                          }`}
                        >
                          {attr}
                        </button>
                      );
                    })}
                  </div>
                </div>

                <div>
                  <label className="text-xs font-semibold text-slate-700 block mb-1.5">
                    UN Sustainable Development Goals (SDGs — Annex A)
                  </label>
                  <div className="flex flex-wrap gap-1.5 max-h-36 overflow-y-auto p-1">
                    {UN_SDGS.map((sdg) => {
                      const selected = sdgGoals.includes(sdg);
                      return (
                        <button
                          key={sdg}
                          type="button"
                          onClick={() => toggleItem(sdgGoals, setSdgGoals, sdg)}
                          className={`px-2 py-1 rounded text-xs border transition-colors ${
                            selected
                              ? 'bg-emerald-700 text-white border-emerald-700'
                              : 'bg-white text-slate-600 border-slate-200 hover:bg-slate-50'
                          }`}
                        >
                          {sdg}
                        </button>
                      );
                    })}
                  </div>
                </div>
              </div>
            )}

            {projectType === 'RESEARCH' && (
              <div className="p-4 rounded-xl border border-violet-200 bg-violet-50/40 grid grid-cols-1 sm:grid-cols-3 gap-3">
                <div>
                  <label className="text-xs font-semibold text-slate-700 block mb-1">Faculty Advisor</label>
                  <input
                    type="text"
                    value={facultyAdvisor}
                    onChange={(e) => setFacultyAdvisor(e.target.value)}
                    placeholder="e.g. Dr. Ambreen Nazir"
                    className="input-field text-sm py-2 bg-white"
                  />
                </div>
                <div>
                  <label className="text-xs font-semibold text-slate-700 block mb-1">Research Focus</label>
                  <input
                    type="text"
                    value={researchDomain}
                    onChange={(e) => setResearchDomain(e.target.value)}
                    placeholder="e.g. NLP, Computer Vision"
                    className="input-field text-sm py-2 bg-white"
                  />
                </div>
                <div>
                  <label className="text-xs font-semibold text-slate-700 block mb-1">Target Venue / Goal</label>
                  <input
                    type="text"
                    value={targetVenue}
                    onChange={(e) => setTargetVenue(e.target.value)}
                    placeholder="e.g. IEEE, ACL, Springer"
                    className="input-field text-sm py-2 bg-white"
                  />
                </div>
              </div>
            )}

            {projectType === 'HACKATHON' && (
              <div className="p-4 rounded-xl border border-amber-200 bg-amber-50/40 grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="text-xs font-semibold text-slate-700 block mb-1">Hackathon / Competition Name</label>
                  <input
                    type="text"
                    value={eventName}
                    onChange={(e) => setEventName(e.target.value)}
                    placeholder="e.g. Softec, NaSCon, GDSC Challenge"
                    className="input-field text-sm py-2 bg-white"
                  />
                </div>
                <div>
                  <label className="text-xs font-semibold text-slate-700 block mb-1">Deadline / Event Dates</label>
                  <input
                    type="text"
                    value={eventDeadline}
                    onChange={(e) => setEventDeadline(e.target.value)}
                    placeholder="e.g. March 15, 2027"
                    className="input-field text-sm py-2 bg-white"
                  />
                </div>
                <div>
                  <label className="text-xs font-semibold text-slate-700 block mb-1">Format</label>
                  <select
                    value={eventFormat}
                    onChange={(e) => setEventFormat(e.target.value)}
                    className="input-field text-sm py-2 bg-white"
                  >
                    <option value="In-Person">In-Person</option>
                    <option value="Online">Online</option>
                    <option value="Hybrid">Hybrid</option>
                  </select>
                </div>
                <div>
                  <label className="text-xs font-semibold text-slate-700 block mb-1">Track / Theme</label>
                  <input
                    type="text"
                    value={prizeTrack}
                    onChange={(e) => setPrizeTrack(e.target.value)}
                    placeholder="e.g. AI Agents, FinTech, HealthTech"
                    className="input-field text-sm py-2 bg-white"
                  />
                </div>
              </div>
            )}

            {projectType === 'COURSE' && (
              <div className="p-4 rounded-xl border border-teal-200 bg-teal-50/40 grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="text-xs font-semibold text-slate-700 block mb-1">GIKI Course Code</label>
                  <input
                    type="text"
                    value={courseCode}
                    onChange={(e) => setCourseCode(e.target.value)}
                    placeholder="e.g. CS222, AI351"
                    className="input-field text-sm py-2 bg-white"
                  />
                </div>
                <div>
                  <label className="text-xs font-semibold text-slate-700 block mb-1">Semester</label>
                  <input
                    type="text"
                    value={courseSemester}
                    onChange={(e) => setCourseSemester(e.target.value)}
                    placeholder="e.g. Fall 2026"
                    className="input-field text-sm py-2 bg-white"
                  />
                </div>
              </div>
            )}

            {projectType === 'GENERAL' && (
              <div className="p-4 rounded-xl border border-slate-200 bg-slate-50/60 grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="text-xs font-semibold text-slate-700 block mb-1">Project Goal (optional)</label>
                  <input
                    type="text"
                    value={generalGoal}
                    onChange={(e) => setGeneralGoal(e.target.value)}
                    placeholder="e.g. Startup MVP, Open Source, Portfolio"
                    className="input-field text-sm py-2 bg-white"
                  />
                </div>
                <div>
                  <label className="text-xs font-semibold text-slate-700 block mb-1">Time Commitment (optional)</label>
                  <input
                    type="text"
                    value={commitmentLevel}
                    onChange={(e) => setCommitmentLevel(e.target.value)}
                    placeholder="e.g. 6-8 hrs/week"
                    className="input-field text-sm py-2 bg-white"
                  />
                </div>
              </div>
            )}
          </div>

          {error && <p className="text-sm text-rose-600">{error}</p>}

          <div className="flex items-center justify-end gap-3 pt-3 border-t border-slate-100">
            <button
              type="button"
              onClick={() => navigate('/projects')}
              className="btn-secondary text-sm py-2 px-4"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting || !effectiveOwnerId}
              className="btn-primary text-sm py-2 px-5 disabled:opacity-50"
            >
              {submitting ? 'Creating Project...' : 'Publish Project'}
            </button>
          </div>
        </form>
      )}
    </div>
  );
};

export default CreateProjectPage;
