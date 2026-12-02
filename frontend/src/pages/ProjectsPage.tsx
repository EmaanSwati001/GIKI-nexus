import React, { useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { getProjects } from '../services/api';
import { usePaged, useDebounced } from '../hooks/usePaged';
import { FilterBar, ShowMore, Select } from '../components/ui/Page';
import SearchInput from '../components/ui/SearchInput';
import LoadingSpinner from '../components/ui/LoadingSpinner';
import ErrorMessage from '../components/ui/ErrorMessage';
import EmptyState from '../components/ui/EmptyState';
import TeammatesHeader from '../components/teammates/TeammatesHeader';
import type { Project } from '../types';

export const ProjectsPage: React.FC = () => {
  const [params] = useSearchParams();
  const [search, setSearch] = useState(params.get('search') || '');
  const [skill, setSkill] = useState(params.get('skill') || '');
  const [status, setStatus] = useState(params.get('status') || 'OPEN');
  const q = useDebounced(search.trim());
  const skillQ = useDebounced(skill.trim());

  const list = usePaged<Project>(
    (skip, limit) => getProjects({ search: q || undefined, skill: skillQ || undefined, status: status || undefined, skip, limit }),
    [q, skillQ, status],
    20
  );

  return (
    <div>
      <TeammatesHeader />

      <FilterBar summary={!list.loading && `${list.total} ${list.total === 1 ? 'project' : 'projects'}`}>
        <SearchInput value={search} onChange={setSearch} placeholder="Search projects" />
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
        <EmptyState title="No projects match" description="Try another search, or post your own project." />
      ) : (
        <>
          <ul className="list">
            {list.items.map((p) => (
              <li key={p.id}>
                <Link to={`/projects/${p.id}`} className="list-row block py-4">
                  <span className="flex items-baseline justify-between gap-4">
                    <span className="font-medium text-slate-900">{p.title}</span>
                    <span className="text-sm text-slate-500 shrink-0">
                      {p.status === 'OPEN'
                        ? `${p.additional_members_needed} ${p.additional_members_needed === 1 ? 'spot' : 'spots'} open`
                        : p.status === 'CLOSED'
                        ? 'Closed'
                        : 'Completed'}
                    </span>
                  </span>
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
            ))}
          </ul>
          <ShowMore shown={list.items.length} total={list.total} onMore={list.more} loading={list.loadingMore} />
        </>
      )}
    </div>
  );
};

export default ProjectsPage;
