import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { getProfiles } from '../services/api';
import { usePaged, useDebounced } from '../hooks/usePaged';
import { FilterBar, ShowMore, Select } from '../components/ui/Page';
import SearchInput from '../components/ui/SearchInput';
import LoadingSpinner from '../components/ui/LoadingSpinner';
import ErrorMessage from '../components/ui/ErrorMessage';
import EmptyState from '../components/ui/EmptyState';
import TeammatesHeader from '../components/teammates/TeammatesHeader';
import { CONTRIBUTOR_ROLES, formatContributorMeta } from '../components/teammates/suggestions';
import type { StudentProfile } from '../types';

export const ProfilesPage: React.FC = () => {
  const [search, setSearch] = useState('');
  const [skill, setSkill] = useState('');
  const [roleFilter, setRoleFilter] = useState('');
  const [year, setYear] = useState('');
  const q = useDebounced(search.trim());
  const skillQ = useDebounced(skill.trim());

  const list = usePaged<StudentProfile>(
    (skip, limit) =>
      getProfiles({
        contributor_role: roleFilter || undefined,
        search: q || undefined,
        skill: skillQ || undefined,
        academic_year: year ? Number(year) : undefined,
        skip,
        limit,
      }),
    [roleFilter, q, skillQ, year],
    20
  );

  return (
    <div>
      <TeammatesHeader />

      <FilterBar summary={!list.loading && `${list.total} ${list.total === 1 ? 'contributor' : 'contributors'} open to collaborating`}>
        <SearchInput value={search} onChange={setSearch} placeholder="Search names, interests or bios" />
        <input
          value={skill}
          onChange={(e) => setSkill(e.target.value)}
          placeholder="Has skill, e.g. React"
          aria-label="Skill"
          className="input-field sm:w-52"
        />
        <Select value={roleFilter} onChange={(e) => setRoleFilter(e.target.value)} aria-label="Role">
          <option value="">All roles</option>
          {CONTRIBUTOR_ROLES.map((r) => (
            <option key={r.value} value={r.value}>
              {r.shortLabel}
            </option>
          ))}
        </Select>
        <Select value={year} onChange={(e) => setYear(e.target.value)} aria-label="Year">
          <option value="">Any year</option>
          {[1, 2, 3, 4].map((y) => (
            <option key={y} value={y}>
              Year {y}
            </option>
          ))}
        </Select>
      </FilterBar>

      {list.error && <ErrorMessage message={list.error} onRetry={list.reload} />}
      {list.loading ? (
        <LoadingSpinner message="Loading contributors…" />
      ) : list.items.length === 0 ? (
        <EmptyState title="No contributors match" description="Try another filter, or create your own profile." />
      ) : (
        <>
          <ul className="list">
            {list.items.map((p) => (
              <li key={p.id}>
                <Link to={`/profiles/${p.id}`} className="list-row block py-4">
                  <span className="flex items-baseline justify-between gap-4">
                    <span className="font-medium text-slate-900">{p.display_name}</span>
                    <span className="text-sm text-slate-500 shrink-0">
                      {formatContributorMeta(p.contributor_role, p.programme, p.academic_year)}
                    </span>
                  </span>
                  {p.bio && <span className="block mt-1 text-sm text-slate-600 line-clamp-2">{p.bio}</span>}
                  <span className="block mt-2 text-sm text-slate-500">
                    {[
                      p.technical_skills?.length ? `Skills: ${p.technical_skills.slice(0, 6).join(', ')}` : '',
                      p.preferred_roles?.length ? `Wants to be: ${p.preferred_roles.join(', ')}` : '',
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

export default ProfilesPage;
