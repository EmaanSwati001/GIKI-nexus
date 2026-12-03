import type { Project, ProjectType } from '../../types';

export interface ProjectTypeMeta {
  value: ProjectType;
  label: string;
  shortLabel: string;
  badgeVariant: 'sky' | 'purple' | 'amber' | 'teal' | 'default';
  description: string;
}

export const PROJECT_TYPES: ProjectTypeMeta[] = [
  {
    value: 'FYP',
    label: 'Final Year Design Project (FYP)',
    shortLabel: 'FYP',
    badgeVariant: 'sky',
    description: '6-credit senior capstone (7th & 8th semesters), subject to GIKI FYP Handbook rules.',
  },
  {
    value: 'RESEARCH',
    label: 'Research Project',
    shortLabel: 'Research',
    badgeVariant: 'purple',
    description: 'Faculty-mentored research, lab experiments, or conference/journal paper.',
  },
  {
    value: 'HACKATHON',
    label: 'Hackathon / Competition',
    shortLabel: 'Hackathon',
    badgeVariant: 'amber',
    description: 'Short-sprint build for competitions like Softec, NaSCon, GDSC, or NASA Space Apps.',
  },
  {
    value: 'COURSE',
    label: 'Course Project',
    shortLabel: 'Course',
    badgeVariant: 'teal',
    description: 'Semester project tied to a specific GIKI course.',
  },
  {
    value: 'GENERAL',
    label: 'General / Side Project',
    shortLabel: 'General',
    badgeVariant: 'default',
    description: 'Open-source tool, startup MVP, society initiative, or portfolio build.',
  },
];

export const PROJECT_TYPE_MAP: Record<ProjectType, ProjectTypeMeta> = PROJECT_TYPES.reduce(
  (acc, item) => {
    acc[item.value] = item;
    return acc;
  },
  {} as Record<ProjectType, ProjectTypeMeta>
);

export const HOSTING_UNITS = ['FCSE', 'FEE', 'FME', 'FMCE', 'DCVE', 'FBS', 'MGS'];

export const FYP_STAGES = [
  'Forming Team & Supervisor',
  'Presentation 1: Title Defense',
  'Presentation 2: Project Specification & Design',
  'Presentation 3: Prototype & Poster',
  'Presentation 4: Final Defense & Report',
];

export const CEP_ATTRIBUTES = [
  'Wide-ranging or conflicting technical, computing, or engineering issues',
  'No obvious solution; requires abstract thinking and originality in analysis',
  'Involves infrequently encountered issues',
  'Outside problems encompassed by standards and codes of practice',
  'Diverse groups of stakeholders with widely varying needs',
  'High-level problem including many component parts or sub-problems',
];

export const UN_SDGS = [
  'SDG 1: No Poverty',
  'SDG 2: Zero Hunger',
  'SDG 3: Good Health and Wellbeing',
  'SDG 4: Quality Education',
  'SDG 5: Gender Equality',
  'SDG 6: Clean Water and Sanitation',
  'SDG 7: Affordable and Clean Energy',
  'SDG 8: Decent Work and Economic Growth',
  'SDG 9: Industry, Innovation, and Infrastructure',
  'SDG 10: Reduced Inequalities',
  'SDG 11: Sustainable Cities and Communities',
  'SDG 12: Responsible Consumption and Production',
  'SDG 13: Climate Action',
  'SDG 14: Life Below Water',
  'SDG 15: Life on Land',
  'SDG 16: Peace, Justice, and Strong Institutions',
  'SDG 17: Partnerships for the Goals',
];

export function formatProjectHighlight(project: Project): string | null {
  const d = project.details || {};
  switch (project.project_type) {
    case 'FYP': {
      const parts: string[] = [];
      if (d.is_idfyp) parts.push('IDFYP');
      if (d.hosting_unit) parts.push(d.hosting_unit);
      if (d.supervisor_name) parts.push(`Supervisor: ${d.supervisor_name}`);
      if (d.fyp_stage) parts.push(d.fyp_stage);
      return parts.join(' · ') || null;
    }
    case 'RESEARCH': {
      const parts: string[] = [];
      if (d.faculty_advisor) parts.push(`Advisor: ${d.faculty_advisor}`);
      if (d.target_venue) parts.push(d.target_venue);
      if (d.research_domain) parts.push(d.research_domain);
      return parts.join(' · ') || null;
    }
    case 'HACKATHON': {
      const parts: string[] = [];
      if (d.event_name) parts.push(d.event_name);
      if (d.format) parts.push(d.format);
      if (d.event_date_or_deadline) parts.push(`Deadline: ${d.event_date_or_deadline}`);
      return parts.join(' · ') || null;
    }
    case 'COURSE': {
      const parts: string[] = [];
      if (d.course_code) parts.push(d.course_code);
      if (d.semester) parts.push(d.semester);
      return parts.join(' · ') || null;
    }
    default: {
      const parts: string[] = [];
      if (d.goal) parts.push(d.goal);
      if (d.commitment_level) parts.push(d.commitment_level);
      return parts.join(' · ') || null;
    }
  }
}
