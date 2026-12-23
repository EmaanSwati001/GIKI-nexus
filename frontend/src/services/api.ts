import {
  Unit,
  Course,
  Faculty,
  Publication,
  Program,
  ResearchArea,
  GraphStats,
  GraphData,
  StudentProfile,
  Project,
  CandidateRecommendation,
  ProjectRecommendation,
  ProjectInterest,
  InterestStatus,
  CourseHubResource,
  NotificationList,
  AuthConfig,
  AuthSession,
  AuthMe,
  FeedPost,
  FeedReply,
} from '../types';

const BASE_URL = '/api/v1';

// Session token from GIKI sign-in; set by AuthContext. Sent on every request
// so the backend can accept the signed-in owner instead of an ownership key.
let authToken: string | null = null;
export function setAuthToken(token: string | null) {
  authToken = token;
}

/** X-Ownership-Key header, omitted when empty (e.g. acting via sign-in). */
function keyHeader(key?: string | null): Record<string, string> {
  const k = (key || '').trim();
  return k ? { 'X-Ownership-Key': k } : {};
}

async function fetchJson<T>(url: string, options: RequestInit = {}): Promise<T> {
  const res = await fetch(url, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...(authToken ? { Authorization: `Bearer ${authToken}` } : {}),
      ...options.headers,
    },
  });

  if (!res.ok) {
    let errDetail = `HTTP ${res.status}: ${res.statusText}`;
    try {
      const data = await res.json();
      if (data.detail) errDetail = typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail);
    } catch {
      // ignore JSON parse error
    }
    throw new Error(errDetail);
  }

  if (res.status === 204) {
    return undefined as T;
  }

  return res.json();
}

// ---------------------------------------------------------------------------
// Health
// ---------------------------------------------------------------------------
export interface HealthStatus {
  status: string;
  app_name: string;
  version: string;
  datasets_loaded: boolean;
  graph_initialized: boolean;
  database_initialized: boolean;
  entity_counts: {
    units: number;
    faculty: number;
    courses: number;
    publications: number;
    research_areas: number;
    programs: number;
  };
  graph: {
    total_nodes?: number;
    total_edges?: number;
    node_count?: number;
    edge_count?: number;
    node_types?: Record<string, number>;
    edge_types?: Record<string, number>;
  };
}

export async function getHealthStatus(): Promise<HealthStatus> {
  return fetchJson<HealthStatus>('/health');
}

// ---------------------------------------------------------------------------
// Academic Units
// ---------------------------------------------------------------------------
export async function getUnits(): Promise<Unit[]> {
  const data = await fetchJson<any>(`${BASE_URL}/units`);
  return Array.isArray(data) ? data : data.items || [];
}

export async function getUnitDetail(unitId: string): Promise<Unit & { faculty?: Faculty[]; programs?: Program[] }> {
  return fetchJson(`${BASE_URL}/units/${encodeURIComponent(unitId)}`);
}

// ---------------------------------------------------------------------------
// Courses
// ---------------------------------------------------------------------------
export async function getCourses(params?: {
  unit?: string;
  program_id?: string;
  is_lab?: boolean;
  level?: 'undergraduate' | 'graduate';
  search?: string;
  skip?: number;
  limit?: number;
}): Promise<{ items: Course[]; total: number; skip: number; limit: number }> {
  const query = new URLSearchParams();
  if (params?.unit) query.set('unit', params.unit);
  if (params?.level) query.set('level', params.level);
  if (params?.program_id) query.set('program_id', params.program_id);
  if (params?.is_lab !== undefined) query.set('is_lab', params.is_lab.toString());
  if (params?.search) query.set('search', params.search);
  if (params?.skip !== undefined) query.set('skip', params.skip.toString());
  if (params?.limit !== undefined) query.set('limit', params.limit.toString());
  return fetchJson(`${BASE_URL}/courses?${query.toString()}`);
}

export async function getCourseDetail(courseCode: string): Promise<Course> {
  return fetchJson<Course>(`${BASE_URL}/courses/${encodeURIComponent(courseCode)}`);
}

export interface PrerequisiteResponse {
  course_code: string;
  direct_prerequisites: string[];
  resolved_prerequisites: Course[];
  unresolved_prerequisites: string[];
  prerequisite_tree: any;
}

export async function getCoursePrerequisites(courseCode: string): Promise<PrerequisiteResponse> {
  return fetchJson<PrerequisiteResponse>(`${BASE_URL}/courses/${encodeURIComponent(courseCode)}/prerequisites`);
}

export async function getCourseRelated(courseCode: string): Promise<{
  course_code: string;
  unit: Unit | null;
  programs: Program[];
  prerequisites: string[];
  dependent_courses: string[];
}> {
  return fetchJson(`${BASE_URL}/courses/${encodeURIComponent(courseCode)}/related`);
}

// ---------------------------------------------------------------------------
// Faculty Members
// ---------------------------------------------------------------------------
export async function getFaculty(params?: {
  unit?: string;
  research_area?: string;
  verified_only?: boolean;
  search?: string;
  skip?: number;
  limit?: number;
}): Promise<{ items: Faculty[]; total: number; skip: number; limit: number }> {
  const query = new URLSearchParams();
  if (params?.unit) query.set('unit', params.unit);
  if (params?.research_area) query.set('research_area', params.research_area);
  if (params?.verified_only) query.set('verified_only', 'true');
  if (params?.search) query.set('search', params.search);
  if (params?.skip !== undefined) query.set('skip', params.skip.toString());
  if (params?.limit !== undefined) query.set('limit', params.limit.toString());
  return fetchJson(`${BASE_URL}/faculty?${query.toString()}`);
}

export async function getFacultyDetail(facultyId: string): Promise<Faculty> {
  return fetchJson<Faculty>(`${BASE_URL}/faculty/${facultyId}`);
}

export async function getFacultyResearchAreas(facultyId: string): Promise<ResearchArea[]> {
  return fetchJson<ResearchArea[]>(`${BASE_URL}/faculty/${facultyId}/research-areas`);
}

export async function getFacultyPublications(facultyId: string): Promise<Publication[]> {
  const data = await fetchJson<any>(`${BASE_URL}/faculty/${facultyId}/publications`);
  return Array.isArray(data) ? data : data.items || [];
}

// ---------------------------------------------------------------------------
// Research Areas
// ---------------------------------------------------------------------------
export async function getResearchAreas(params?: {
  unit?: string;
  search?: string;
  skip?: number;
  limit?: number;
}): Promise<{ items: ResearchArea[]; total: number; skip: number; limit: number }> {
  const query = new URLSearchParams();
  if (params?.unit) query.set('unit', params.unit);
  if (params?.search) query.set('search', params.search);
  if (params?.skip !== undefined) query.set('skip', params.skip.toString());
  if (params?.limit !== undefined) query.set('limit', params.limit.toString());
  return fetchJson(`${BASE_URL}/research-areas?${query.toString()}`);
}

export async function getResearchAreaDetail(areaId: string): Promise<ResearchArea> {
  return fetchJson<ResearchArea>(`${BASE_URL}/research-areas/${areaId}`);
}

export async function getResearchAreaFaculty(areaId: string): Promise<Faculty[]> {
  return fetchJson<Faculty[]>(`${BASE_URL}/research-areas/${areaId}/faculty`);
}

// ---------------------------------------------------------------------------
// Degree Programs
// ---------------------------------------------------------------------------
export async function getPrograms(unit?: string): Promise<Program[]> {
  const query = unit ? `?unit=${encodeURIComponent(unit)}` : '';
  const data = await fetchJson<any>(`${BASE_URL}/programs${query}`);
  return Array.isArray(data) ? data : data.items || [];
}

export async function getProgramDetail(programId: string): Promise<Program> {
  return fetchJson<Program>(`${BASE_URL}/programs/${programId}`);
}

export async function getProgramCurriculum(programId: string): Promise<any> {
  return fetchJson(`${BASE_URL}/programs/${programId}/curriculum`);
}

// ---------------------------------------------------------------------------
// Publications
// ---------------------------------------------------------------------------
export async function getPublications(params?: {
  faculty_id?: string;
  pub_type?: string;
  year?: number;
  search?: string;
  skip?: number;
  limit?: number;
}): Promise<{ items: Publication[]; total: number; skip: number; limit: number }> {
  const query = new URLSearchParams();
  if (params?.faculty_id) query.set('faculty_id', params.faculty_id);
  if (params?.pub_type) query.set('pub_type', params.pub_type);
  if (params?.year) query.set('year', params.year.toString());
  if (params?.search) query.set('search', params.search);
  if (params?.skip !== undefined) query.set('skip', params.skip.toString());
  if (params?.limit !== undefined) query.set('limit', params.limit.toString());
  return fetchJson(`${BASE_URL}/publications?${query.toString()}`);
}

// ---------------------------------------------------------------------------
// Unified Search & Knowledge Graph
// ---------------------------------------------------------------------------
export async function searchAcademic(query: string, limit = 20): Promise<any[]> {
  return fetchJson<any[]>(`${BASE_URL}/search?q=${encodeURIComponent(query)}&limit=${limit}`);
}

export async function getGraphStats(): Promise<GraphStats> {
  return fetchJson<GraphStats>(`${BASE_URL}/graph/stats`);
}

export async function getEntitySubgraph(entityType: string, entityId: string, depth = 1): Promise<GraphData> {
  return fetchJson<GraphData>(
    `${BASE_URL}/graph/entity/${encodeURIComponent(entityType)}/${encodeURIComponent(entityId)}?depth=${depth}`
  );
}

// ---------------------------------------------------------------------------
// Module B: Teammate Finder
// ---------------------------------------------------------------------------
export async function getProfiles(params?: {
  contributor_role?: string;
  programme?: string;
  academic_year?: number;
  skill?: string;
  domain?: string;
  role?: string;
  search?: string;
  skip?: number;
  limit?: number;
}): Promise<{ items: StudentProfile[]; total: number; skip: number; limit: number }> {
  const query = new URLSearchParams();
  if (params?.contributor_role) query.set('contributor_role', params.contributor_role);
  if (params?.programme) query.set('programme', params.programme);
  if (params?.academic_year) query.set('academic_year', params.academic_year.toString());
  if (params?.skill) query.set('skill', params.skill);
  if (params?.domain) query.set('domain', params.domain);
  if (params?.role) query.set('role', params.role);
  if (params?.search) query.set('search', params.search);
  if (params?.skip !== undefined) query.set('skip', params.skip.toString());
  if (params?.limit !== undefined) query.set('limit', params.limit.toString());
  return fetchJson(`${BASE_URL}/teammates/profiles?${query.toString()}`);
}

export async function getProfile(profileId: string): Promise<StudentProfile> {
  return fetchJson<StudentProfile>(`${BASE_URL}/teammates/profiles/${profileId}`);
}

export async function createProfile(data: any): Promise<StudentProfile & { ownership_key: string }> {
  return fetchJson<StudentProfile & { ownership_key: string }>(`${BASE_URL}/teammates/profiles`, {
    method: 'POST',
    body: JSON.stringify(data),
  });
}

export async function updateProfile(profileId: string, data: any, ownershipKey: string): Promise<StudentProfile> {
  return fetchJson<StudentProfile>(`${BASE_URL}/teammates/profiles/${profileId}`, {
    method: 'PUT',
    headers: keyHeader(ownershipKey),
    body: JSON.stringify(data),
  });
}

export async function updateProfileVisibility(profileId: string, visibility: string, ownershipKey: string): Promise<StudentProfile> {
  return fetchJson<StudentProfile>(`${BASE_URL}/teammates/profiles/${profileId}/visibility`, {
    method: 'PATCH',
    headers: keyHeader(ownershipKey),
    body: JSON.stringify({ visibility }),
  });
}

export async function deactivateProfile(profileId: string, ownershipKey: string): Promise<{ status: string; profile_id: string }> {
  return fetchJson(`${BASE_URL}/teammates/profiles/${profileId}/deactivate`, {
    method: 'POST',
    headers: keyHeader(ownershipKey),
  });
}

export async function deleteProfile(profileId: string, ownershipKey: string): Promise<{ status: string; profile_id: string }> {
  return fetchJson(`${BASE_URL}/teammates/profiles/${profileId}`, {
    method: 'DELETE',
    headers: keyHeader(ownershipKey),
  });
}

export async function getProfileInterests(profileId: string, ownershipKey: string): Promise<ProjectInterest[]> {
  return fetchJson<ProjectInterest[]>(`${BASE_URL}/teammates/profiles/${profileId}/interests`, {
    headers: keyHeader(ownershipKey),
  });
}

// Projects
export async function getFypRules(): Promise<any> {
  return fetchJson(`${BASE_URL}/teammates/fyp-rules`);
}

export async function getProjects(params?: {
  domain?: string;
  skill?: string;
  role?: string;
  project_type?: string;
  status?: string;
  search?: string;
  skip?: number;
  limit?: number;
}): Promise<{ items: Project[]; total: number; skip: number; limit: number }> {
  const query = new URLSearchParams();
  if (params?.domain) query.set('domain', params.domain);
  if (params?.skill) query.set('skill', params.skill);
  if (params?.role) query.set('role', params.role);
  if (params?.project_type) query.set('project_type', params.project_type);
  if (params?.status) query.set('status', params.status);
  if (params?.search) query.set('search', params.search);
  if (params?.skip !== undefined) query.set('skip', params.skip.toString());
  if (params?.limit !== undefined) query.set('limit', params.limit.toString());
  return fetchJson(`${BASE_URL}/teammates/projects?${query.toString()}`);
}

export async function getProject(projectId: string): Promise<Project> {
  return fetchJson<Project>(`${BASE_URL}/teammates/projects/${projectId}`);
}

// `profileKey` is the ownership key of the profile named in `owner_id`.
export async function createProject(
  data: any,
  profileKey: string
): Promise<Project & { ownership_key: string }> {
  return fetchJson<Project & { ownership_key: string }>(`${BASE_URL}/teammates/projects`, {
    method: 'POST',
    headers: keyHeader(profileKey),
    body: JSON.stringify(data),
  });
}

export async function updateProject(projectId: string, data: any, ownershipKey: string): Promise<Project> {
  return fetchJson<Project>(`${BASE_URL}/teammates/projects/${projectId}`, {
    method: 'PUT',
    headers: keyHeader(ownershipKey),
    body: JSON.stringify(data),
  });
}

export async function closeProject(projectId: string, ownershipKey: string): Promise<Project> {
  return fetchJson<Project>(`${BASE_URL}/teammates/projects/${projectId}/close`, {
    method: 'POST',
    headers: keyHeader(ownershipKey),
  });
}

export async function deleteProject(projectId: string, ownershipKey: string): Promise<void> {
  return fetchJson<void>(`${BASE_URL}/teammates/projects/${projectId}`, {
    method: 'DELETE',
    headers: keyHeader(ownershipKey),
  });
}

export async function getProjectRecommendations(projectId: string, limit = 20): Promise<CandidateRecommendation[]> {
  return fetchJson<CandidateRecommendation[]>(`${BASE_URL}/teammates/projects/${projectId}/recommendations?limit=${limit}`);
}

export async function getStudentProjectRecommendations(profileId: string, limit = 20): Promise<ProjectRecommendation[]> {
  return fetchJson<ProjectRecommendation[]>(`${BASE_URL}/teammates/profiles/${profileId}/recommendations?limit=${limit}`);
}

// `profileKey` is the ownership key of the applicant profile in `profile_id`.
export async function expressInterest(
  projectId: string,
  data: {
    profile_id: string;
    proposed_role?: string;
    message?: string;
    contact_email?: string;
    contact_phone?: string;
  },
  profileKey: string
): Promise<ProjectInterest> {
  return fetchJson<ProjectInterest>(`${BASE_URL}/teammates/projects/${projectId}/interest`, {
    method: 'POST',
    headers: keyHeader(profileKey),
    body: JSON.stringify(data),
  });
}

export async function getProjectInterests(projectId: string, ownerKey: string): Promise<ProjectInterest[]> {
  return fetchJson<ProjectInterest[]>(`${BASE_URL}/teammates/projects/${projectId}/interests`, {
    headers: keyHeader(ownerKey),
  });
}

export async function respondToInterest(
  interestId: string,
  action: InterestStatus,
  ownerKey: string
): Promise<ProjectInterest> {
  return fetchJson<ProjectInterest>(`${BASE_URL}/teammates/interests/${interestId}/respond`, {
    method: 'POST',
    headers: keyHeader(ownerKey),
    body: JSON.stringify({ action }),
  });
}

// ---------------------------------------------------------------------------
// Milestone 4: CourseHub Resource Discovery
// ---------------------------------------------------------------------------
export async function searchCourseHubResources(params?: {
  q?: string;
  faculty?: string;
  program_id?: string;
  skip?: number;
  limit?: number;
}): Promise<{
  total: number;
  skip: number;
  limit: number;
  faculties: string[];
  items: CourseHubResource[];
}> {
  const query = new URLSearchParams();
  if (params?.q) query.set('q', params.q);
  if (params?.faculty) query.set('faculty', params.faculty);
  if (params?.program_id) query.set('program_id', params.program_id);
  if (params?.skip !== undefined) query.set('skip', params.skip.toString());
  if (params?.limit !== undefined) query.set('limit', params.limit.toString());
  return fetchJson(`${BASE_URL}/coursehub/resources?${query.toString()}`);
}

export async function getCourseResources(courseCode: string): Promise<CourseHubResource[]> {
  return fetchJson<CourseHubResource[]>(`${BASE_URL}/courses/${encodeURIComponent(courseCode)}/resources`);
}

// ---------------------------------------------------------------------------
// Milestone 3: AI Academic Assistant
// ---------------------------------------------------------------------------
export interface AssistantCitation {
  entity_type: string;
  id: string;
  label: string;
  internal_path: string;
}

export interface AssistantResponse {
  question: string;
  question_type: 'academic' | 'research' | 'hybrid';
  routing_reason: string;
  agents_used: string[];
  trace: string[];
  answer: string;
  verified_facts: string[];
  missing_or_uncertain: string[];
  citations: AssistantCitation[];
  coursehub_links: {
    id: string;
    code: string;
    alt_code?: string | null;
    name: string;
    program_name?: string | null;
    nexus_course_code?: string | null;
    coursehub_url: string;
  }[];
  online_resources?: {
    title: string;
    provider: string;
    kind: string;
    url: string;
    note?: string;
  }[];
  llm_info: {
    provider: string;
    model: string;
    mode: string;
  };
  conversation_id?: string | null;
  conversation_title?: string | null;
}

export interface AssistantConversationSummary {
  id: string;
  title: string;
  message_count: number;
  preview: string;
  created_at: string;
  updated_at: string;
}

export interface AssistantConversationMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  meta?: Partial<AssistantResponse> | null;
  created_at: string;
}

export interface AssistantConversationDetail {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
  messages: AssistantConversationMessage[];
}

export async function getAssistantStatus(): Promise<any> {
  return fetchJson(`${BASE_URL}/assistant/status`);
}

export async function askAssistant(
  question: string,
  history: { role: 'user' | 'assistant'; content: string }[] = [],
  conversationId?: string | null
): Promise<AssistantResponse> {
  return fetchJson<AssistantResponse>(`${BASE_URL}/assistant/ask`, {
    method: 'POST',
    body: JSON.stringify({
      question,
      history,
      ...(conversationId ? { conversation_id: conversationId } : {}),
    }),
  });
}

export async function getAssistantConversations(): Promise<AssistantConversationSummary[]> {
  return fetchJson<AssistantConversationSummary[]>(`${BASE_URL}/assistant/conversations`);
}

export async function getAssistantConversation(
  conversationId: string
): Promise<AssistantConversationDetail> {
  return fetchJson<AssistantConversationDetail>(
    `${BASE_URL}/assistant/conversations/${encodeURIComponent(conversationId)}`
  );
}

export async function renameAssistantConversation(
  conversationId: string,
  title: string
): Promise<{ id: string; title: string; updated_at: string }> {
  return fetchJson(`${BASE_URL}/assistant/conversations/${encodeURIComponent(conversationId)}`, {
    method: 'PATCH',
    body: JSON.stringify({ title }),
  });
}

export async function deleteAssistantConversation(
  conversationId: string
): Promise<{ deleted: boolean; id: string }> {
  return fetchJson(`${BASE_URL}/assistant/conversations/${encodeURIComponent(conversationId)}`, {
    method: 'DELETE',
  });
}

// ---------------------------------------------------------------------------
// Teammate workflow: withdraw, leave/remove, notifications
// ---------------------------------------------------------------------------

export async function withdrawInterest(interestId: string, profileKey: string): Promise<ProjectInterest> {
  return fetchJson<ProjectInterest>(`${BASE_URL}/teammates/interests/${interestId}/withdraw`, {
    method: 'POST',
    headers: keyHeader(profileKey),
  });
}

/** Owner removes a member (project key), or a member leaves (their profile key). */
export async function removeProjectMember(projectId: string, profileId: string, key: string): Promise<Project> {
  return fetchJson<Project>(`${BASE_URL}/teammates/projects/${projectId}/members/${profileId}`, {
    method: 'DELETE',
    headers: keyHeader(key),
  });
}

export async function getNotifications(profileId: string, profileKey: string): Promise<NotificationList> {
  return fetchJson<NotificationList>(`${BASE_URL}/teammates/profiles/${profileId}/notifications`, {
    headers: keyHeader(profileKey),
  });
}

export async function markNotificationsRead(
  profileId: string,
  profileKey: string,
  ids?: string[]
): Promise<{ marked_read: number }> {
  return fetchJson<{ marked_read: number }>(`${BASE_URL}/teammates/profiles/${profileId}/notifications/read`, {
    method: 'POST',
    headers: keyHeader(profileKey),
    body: JSON.stringify(ids ? { ids } : {}),
  });
}

// ---------------------------------------------------------------------------
// GIKI sign-in
// ---------------------------------------------------------------------------

export async function getAuthConfig(): Promise<AuthConfig> {
  return fetchJson<AuthConfig>(`${BASE_URL}/auth/config`);
}

export async function signInWithGoogle(credential: string): Promise<AuthSession> {
  return fetchJson<AuthSession>(`${BASE_URL}/auth/google`, {
    method: 'POST',
    body: JSON.stringify({ credential }),
  });
}

export async function registerAccount(data: {
  name: string;
  email: string;
  password: string;
}): Promise<AuthSession> {
  return fetchJson<AuthSession>(`${BASE_URL}/auth/register`, {
    method: 'POST',
    body: JSON.stringify(data),
  });
}

export async function loginAccount(data: {
  email: string;
  password: string;
}): Promise<AuthSession> {
  return fetchJson<AuthSession>(`${BASE_URL}/auth/login`, {
    method: 'POST',
    body: JSON.stringify(data),
  });
}

export async function forgotPassword(email: string): Promise<{
  status: string;
  email_sent: boolean;
  message: string;
  dev_reset_code?: string;
}> {
  return fetchJson(`${BASE_URL}/auth/forgot-password`, {
    method: 'POST',
    body: JSON.stringify({ email }),
  });
}

export async function resetPassword(data: {
  email: string;
  reset_code: string;
  new_password: string;
}): Promise<{ status: string; message: string }> {
  return fetchJson(`${BASE_URL}/auth/reset-password`, {
    method: 'POST',
    body: JSON.stringify(data),
  });
}

export async function changePassword(data: {
  current_password: string;
  new_password: string;
}): Promise<{ status: string; message: string }> {
  return fetchJson(`${BASE_URL}/auth/change-password`, {
    method: 'POST',
    body: JSON.stringify(data),
  });
}

export async function getMe(): Promise<AuthMe> {
  return fetchJson<AuthMe>(`${BASE_URL}/auth/me`);
}

// ---------------------------------------------------------------------------
// Project Feed (Twitter / Threads-style stream)
// ---------------------------------------------------------------------------

export async function getFeedPosts(params?: {
  project_type?: string;
  post_kind?: string;
  search?: string;
  tag?: string;
  sort?: 'latest' | 'popular';
  voter_key?: string;
  skip?: number;
  limit?: number;
}): Promise<{ items: FeedPost[]; total: number; skip: number; limit: number }> {
  const query = new URLSearchParams();
  if (params?.project_type) query.set('project_type', params.project_type);
  if (params?.post_kind) query.set('post_kind', params.post_kind);
  if (params?.search) query.set('search', params.search);
  if (params?.tag) query.set('tag', params.tag);
  if (params?.sort) query.set('sort', params.sort);
  if (params?.voter_key) query.set('voter_key', params.voter_key);
  if (params?.skip !== undefined) query.set('skip', params.skip.toString());
  if (params?.limit !== undefined) query.set('limit', params.limit.toString());
  return fetchJson(`${BASE_URL}/teammates/feed?${query.toString()}`);
}

export async function createFeedPost(
  data: {
    author_profile_id: string;
    project_id?: string | null;
    project_type: string;
    post_kind: string;
    content: string;
    tags: string[];
  },
  profileKey: string
): Promise<FeedPost> {
  return fetchJson<FeedPost>(`${BASE_URL}/teammates/feed`, {
    method: 'POST',
    headers: keyHeader(profileKey),
    body: JSON.stringify(data),
  });
}

export async function deleteFeedPost(postId: string, profileKey: string): Promise<{ status: string }> {
  return fetchJson<{ status: string }>(`${BASE_URL}/teammates/feed/${postId}`, {
    method: 'DELETE',
    headers: keyHeader(profileKey),
  });
}

export async function toggleFeedLike(
  postId: string,
  voterKey: string
): Promise<{ post_id: string; liked: boolean; likes_count: number }> {
  return fetchJson(`${BASE_URL}/teammates/feed/${postId}/like`, {
    method: 'POST',
    body: JSON.stringify({ voter_key: voterKey }),
  });
}

export async function getFeedReplies(postId: string, voterKey?: string): Promise<FeedReply[]> {
  const qs = voterKey ? `?voter_key=${encodeURIComponent(voterKey)}` : '';
  return fetchJson<FeedReply[]>(`${BASE_URL}/teammates/feed/${postId}/replies${qs}`);
}

export async function createFeedReply(
  postId: string,
  data: { author_profile_id: string; content: string },
  profileKey: string
): Promise<FeedReply> {
  return fetchJson<FeedReply>(`${BASE_URL}/teammates/feed/${postId}/replies`, {
    method: 'POST',
    headers: keyHeader(profileKey),
    body: JSON.stringify(data),
  });
}

export async function toggleFeedReplyLike(
  replyId: string,
  voterKey: string
): Promise<{ reply_id: string; liked: boolean; likes_count: number }> {
  return fetchJson(`${BASE_URL}/teammates/feed/replies/${replyId}/like`, {
    method: 'POST',
    body: JSON.stringify({ voter_key: voterKey }),
  });
}

export async function deleteFeedReply(
  replyId: string,
  profileKey: string
): Promise<{ deleted: boolean; reply_id: string }> {
  return fetchJson(`${BASE_URL}/teammates/feed/replies/${replyId}`, {
    method: 'DELETE',
    headers: keyHeader(profileKey),
  });
}
