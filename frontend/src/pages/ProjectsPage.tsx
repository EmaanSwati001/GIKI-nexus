import React, { useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { getProjects } from '../services/api';
import { usePaged, useDebounced } from '../hooks/usePaged';
import { FilterBar, ShowMore, Select } from '../components/ui/Page';
import SearchInput from '../components/ui/SearchInput';
import LoadingSpinner from '../components/ui/LoadingSpinner';
import ErrorMessage from '../components/ui/ErrorMessage';
import EmptyState from '../components/ui/EmptyState';
import Badge from '../components/ui/Badge';
import TeammatesHeader from '../components/teammates/TeammatesHeader';
import {
  PROJECT_TYPES,
  PROJECT_TYPE_MAP,
  formatProjectHighlight,
} from '../components/teammates/projectCategories';
import type { Project } from '../types';

export const ProjectsPage: React.FC = () => {
  const [params] = useSearchParams();
  const [search, setSearch] = useState(params.get('search') || '');
  const [skill, setSkill] = useState(params.get('skill') || '');
  const [projectType, setProjectType] = useState(params.get('type') || '');
  const [status, setStatus] = useState(params.get('status') || 'OPEN');
  const q = useDebounced(search.trim());
  const skillQ = useDebounced(skill.trim());

  const list = usePaged<Project>(
    (skip, limit) =>
      getProjects({
        search: q || undefined,
        skill: skillQ || undefined,
        project_type: projectType || undefined,
        status: status || undefined,
        skip,
        limit,
      }),
    [q, skillQ, projectType, status],
    20
  );

  return (
    <div>
      <TeammatesHeader />

      {/* Category Filter Tabs */}
      <div className="flex flex-wrap items-center gap-2 mb-4">
        <button
          type="button"
          onClick={() => setProjectType('')}
          className={`px-3 py-1.5 rounded-full text-xs font-medium border transition-colors ${
            projectType === ''
              ? 'bg-slate-900 text-white border-slate-900'
              : 'bg-white text-slate-600 border-slate-200 hover:bg-slate-50'
          }`}
        >
          All Projects
        </button>
        {PROJECT_TYPES.map((pt) => (
          <button
            key={pt.value}
            type="button"
            onClick={() => setProjectType(pt.value)}
            className={`px-3 py-1.5 rounded-full text-xs font-medium border transition-colors ${
              projectType === pt.value
                ? 'bg-slate-900 text-white border-slate-900'
                : 'bg-white text-slate-600 border-slate-200 hover:bg-slate-50'
            }`}
          >
            {pt.shortLabel}
          </button>
        ))}
      </div>

      <FilterBar summary={!list.loading && `${list.total} ${list.total === 1 ? 'project' : 'projects'}`}>
        <SearchInput value={search} onChange={setSearch} placeholder="Search projects, topics, courses, supervisors" />
        <input
          value={skill}
          onChange={(e) => setSkill(e.target.value)}
          placeholder="Needs skill, e.g. Python"
          aria-label="Required skill"
          className="input-field sm:w-56"
        />
        <Select value={status} onChange={(e) => setStatus(e.target.value)} aria-label="Status">
          <option value="OPEN">Recruiting</option>
          <option value="CLOSED">Closed</option>
          <option value="COMPLETED">Completed</option>
        </Select>
      </FilterBar>

      {list.error && <ErrorMessage message={list.error} onRetry={list.reload} />}
      {list.loading ? (
        <LoadingSpinner message="Loading projects…" />
      ) : list.items.length === 0 ? (
        <EmptyState title="No projects match" description="Try another category or search, or post your own project." />
      ) : (
        <>
          <ul className="list">
            {list.items.map((p) => {
              const typeMeta = PROJECT_TYPE_MAP[p.project_type || 'GENERAL'] || PROJECT_TYPE_MAP.GENERAL;
              const highlight = formatProjectHighlight(p);
              return (
                <li key={p.id}>
                  <Link to={`/projects/${p.id}`} className="list-row block py-4">
                    <span className="flex items-baseline justify-between gap-4">
                      <span className="flex flex-wrap items-center gap-2 min-w-0">
                        <Badge variant={typeMeta.badgeVariant} size="sm">
                          {p.project_type === 'FYP' && p.details?.is_idfyp ? 'IDFYP' : typeMeta.shortLabel}
                        </Badge>
                        <span className="font-medium text-slate-900">{p.title}</span>
                      </span>
                      <span className="text-sm text-slate-500 shrink-0">
                        {p.status === 'OPEN'
                          ? `${p.additional_members_needed} ${p.additional_members_needed === 1 ? 'spot' : 'spots'} open`
                          : p.status === 'CLOSED'
                          ? 'Closed'
                          : 'Completed'}
                      </span>
                    </span>
                    {highlight && (
                      <span className="block mt-1 text-xs font-medium text-slate-600">{highlight}</span>
                    )}
                    <span className="block mt-1 text-sm text-slate-600 line-clamp-2">{p.description}</span>
                    <span className="block mt-2 text-sm text-slate-500">
                      {[
                        p.required_skills?.length ? `Skills: ${p.required_skills.join(', ')}` : '',
                        p.preferred_roles?.length ? `Roles: ${p.preferred_roles.join(', ')}` : '',
                        `${p.members?.length || 1} on the team`,
                      ]
                        .filter(Boolean)
                        .join(' · ')}
                    </span>
                  </Link>
                </li>
              );
            })}
          </ul>
          <ShowMore shown={list.items.length} total={list.total} onMore={list.more} loading={list.loadingMore} />
        </>
      )}
    </div>
  );
};

export default ProjectsPage;
