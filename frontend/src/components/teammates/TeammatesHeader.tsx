import React from 'react';
import { Link, NavLink } from 'react-router-dom';
import { PageHeader } from '../ui/Page';

/** Shared title, tabs and actions for the Teammates section (projects and students). */
export const TeammatesHeader: React.FC = () => (
  <PageHeader
    title="Teammates & Collaborators"
    description="Find collaborators for FYPs, research, courses, or hackathons — open to students, MS/PhD scholars, researchers, and faculty across GIKI. Contact details are only shared after both sides agree."
    actions={
      <>
        <Link to="/profiles/new" className="btn-secondary">
          Create a profile
        </Link>
        <Link to="/projects/new" className="btn-primary">
          Post a project
        </Link>
      </>
    }
  >
    <nav className="mt-6 flex gap-6 border-b border-slate-200" aria-label="Teammates">
      {[
        { to: '/feed', label: 'Project Feed' },
        { to: '/projects', label: 'Projects' },
        { to: '/profiles', label: 'Contributors' },
      ].map((t) => (
        <NavLink
          key={t.to}
          to={t.to}
          end
          className={({ isActive }) =>
            `-mb-px pb-2.5 text-sm border-b-2 ${
              isActive ? 'border-accent-700 text-slate-900 font-medium' : 'border-transparent text-slate-500 hover:text-slate-800'
            }`
          }
        >
          {t.label}
        </NavLink>
      ))}
    </nav>
  </PageHeader>
);

export default TeammatesHeader;
