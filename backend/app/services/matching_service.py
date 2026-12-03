"""
Explainable Rule-Based Matching Engine for GIKI Nexus Teammate Finder.
Evaluates candidate profiles against project requirements and student preferences
without black-box ML or LLM hallucinations.

Final Scoring Weight Distribution (Total = 100):
  - Skill Match & Complementarity : 35 pts
  - Domain & Research Interests   : 25 pts
  - Preferred Role Compatibility  : 15 pts
  - Availability Compatibility    : 15 pts
  - Experience / Academic Year    : 10 pts
"""

from typing import List, Dict, Set, Tuple, Optional
import re

from backend.app.models.teammates import StudentProfile, Project, ProfileVisibility, ProjectType
from backend.app.schemas.teammates import CandidateRecommendation, ProjectRecommendation


CANONICAL_ALIASES: Dict[str, str] = {
    "ml": "machine learning",
    "ai": "artificial intelligence",
    "dl": "deep learning",
    "nlp": "natural language processing",
    "cv": "computer vision",
    "llm": "large language models",
    "llms": "large language models",
    "iot": "internet of things",
    "internet of things (iot)": "internet of things",
    "ros2": "ros",
    "nextjs": "next.js",
    "reactjs": "react",
    "react.js": "react",
    "nodejs": "node.js",
    "tailwindcss": "tailwind css",
    "sklearn": "scikit-learn",
    "postgres": "postgresql",
    "ts": "typescript",
    "js": "javascript",
    "cybersecurity": "cyber security",
    "cyber-security": "cyber security",
    "ui/ux": "ui/ux design",
}


def _canonicalize_token(value: str) -> str:
    """Normalize a skill, domain, or role token with deterministic alias mapping."""
    clean = re.sub(r"\s+", " ", (value or "").strip().lower())
    return CANONICAL_ALIASES.get(clean, clean)


def _normalize_string_set(items: List[str]) -> Set[str]:
    """Normalize strings to canonical lowercase tokens for robust comparison."""
    result = set()
    for item in items or []:
        if isinstance(item, str):
            canon = _canonicalize_token(item)
            if canon:
                result.add(canon)
    return result


def _find_matching_items(list_a: List[str], list_b: List[str]) -> List[str]:
    """Find case-insensitive canonical common items, preserving presentation casing from list_a."""
    norm_b = _normalize_string_set(list_b)
    matches = []
    seen = set()
    for item in list_a or []:
        if isinstance(item, str):
            key = _canonicalize_token(item)
            if key and key in norm_b and key not in seen:
                seen.add(key)
                matches.append(item.strip())
    return matches


def _find_role_matches(cand_roles: List[str], proj_roles: List[str]) -> List[str]:
    """Match roles by canonical equality or meaningful multi-character role token overlap."""
    exact = _find_matching_items(cand_roles, proj_roles)
    if exact:
        return exact

    matches: List[str] = []
    seen: Set[str] = set()
    proj_tokens_map = {
        pr: {t for t in re.findall(r"[a-z0-9]+", pr.lower()) if len(t) >= 3 and t not in {"lead", "engineer", "developer", "dev", "specialist"}}
        for pr in (proj_roles or []) if isinstance(pr, str)
    }
    for cr in (cand_roles or []):
        if not isinstance(cr, str):
            continue
        c_tokens = {t for t in re.findall(r"[a-z0-9]+", cr.lower()) if len(t) >= 3 and t not in {"lead", "engineer", "developer", "dev", "specialist"}}
        if not c_tokens:
            continue
        for pr, p_tokens in proj_tokens_map.items():
            if c_tokens & p_tokens:
                key = cr.strip().lower()
                if key not in seen:
                    seen.add(key)
                    matches.append(cr.strip())
                break
    return matches


def _score_availability(availability: Optional[str]) -> Tuple[float, bool]:
    """Score weekly availability out of 15.0 pts without boosting missing entries."""
    if not availability or not availability.strip() or availability.strip().lower() in {"not specified", "none", "n/a"}:
        return 7.5, True

    avail = availability.strip().lower()
    if "flexible" in avail or "full" in avail:
        return 15.0, True

    numbers = [int(n) for n in re.findall(r"\d+", avail)]
    if numbers:
        max_hrs = max(numbers)
        if max_hrs >= 15:
            return 15.0, True
        if max_hrs >= 10:
            return 12.0, True
        if max_hrs >= 5:
            return 9.0, True
        return 6.0, True

    return 9.0, True


class MatchingEngine:
    """
    Transparent, explainable scoring engine for candidate-project compatibility.

    Final Scoring Weight Distribution (Total = 100):
      - Skill Match & Complementarity : 35% (fills critical missing team needs)
      - Domain & Research Interests   : 25% (shared topical focus)
      - Preferred Role Compatibility  : 15% (fills requested team role)
      - Availability Compatibility    : 15% (aligned time commitment)
      - Experience / Academic Year    : 10% (practical track record)
    """

    SKILL_WEIGHT: float = 35.0
    INTEREST_WEIGHT: float = 25.0
    ROLE_WEIGHT: float = 15.0
    AVAILABILITY_WEIGHT: float = 15.0
    EXPERIENCE_WEIGHT: float = 10.0

    @classmethod
    def evaluate_candidate_for_project(
        cls,
        candidate: StudentProfile,
        project: Project,
        current_team_profiles: List[StudentProfile],
    ) -> CandidateRecommendation:
        """
        Evaluate a single student candidate against a project's technical and team requirements.
        """
        # 1. Skills Evaluation (Weight: 35)
        req_skills = project.required_skills or []
        cand_skills = candidate.technical_skills or []

        team_skills_set: Set[str] = set()
        for member in current_team_profiles:
            team_skills_set.update(_normalize_string_set(member.technical_skills or []))

        req_norm = _normalize_string_set(req_skills)
        missing_team_skills_norm = req_norm - team_skills_set

        matching_skills = _find_matching_items(cand_skills, req_skills)
        missing_skills_covered = [
            s.strip() for s in cand_skills
            if isinstance(s, str) and _canonicalize_token(s) in missing_team_skills_norm
        ]

        if req_skills:
            coverage_ratio = len(matching_skills) / max(1, len(req_skills))
            skill_base_score = min(22.0, coverage_ratio * 22.0)

            if missing_team_skills_norm:
                fill_ratio = len(missing_skills_covered) / max(1, len(missing_team_skills_norm))
                skill_bonus = min(13.0, fill_ratio * 13.0)
            else:
                skill_bonus = 7.0 if matching_skills else 0.0

            skill_score = min(cls.SKILL_WEIGHT, skill_base_score + skill_bonus)
        else:
            skill_score = 17.5 if cand_skills else 8.0

        # 2. Domain & Research Interests (Weight: 25)
        proj_domains = project.domains or []
        cand_domains = (candidate.preferred_domains or []) + (candidate.research_interests or [])
        shared_interests = _find_matching_items(cand_domains, proj_domains)

        if proj_domains:
            domain_ratio = len(shared_interests) / max(1, min(3, len(proj_domains)))
            interest_score = min(cls.INTEREST_WEIGHT, domain_ratio * cls.INTEREST_WEIGHT)
        else:
            interest_score = 12.5 if cand_domains else 5.0

        # 3. Role Compatibility (Weight: 15)
        proj_roles = project.preferred_roles or []
        cand_roles = candidate.preferred_roles or []
        role_matches = _find_role_matches(cand_roles, proj_roles)
        role_compatible = len(role_matches) > 0

        if proj_roles:
            if role_compatible:
                role_score = cls.ROLE_WEIGHT
            elif not cand_roles or any("flexible" in r.lower() for r in cand_roles if isinstance(r, str)):
                role_score = 10.0
                role_compatible = True
            else:
                role_score = 0.0
        else:
            role_score = 12.0
            role_compatible = True

        # 4. Availability Compatibility (Weight: 15)
        avail_score, avail_compatible = _score_availability(candidate.availability)

        # 5. Experience & Academic Year (Weight: 10)
        exp_score = 0.0
        exp_text = (candidate.previous_experience or "").strip()
        if len(exp_text) >= 15:
            exp_score += 6.0
        elif len(exp_text) > 0:
            exp_score += 3.0

        cand_role = (getattr(candidate, "contributor_role", "UNDERGRAD") or "UNDERGRAD").upper()
        ptype = getattr(project, "project_type", None) or ProjectType.GENERAL
        proj_details = getattr(project, "details", None) or {}
        if cand_role in ("FACULTY", "RESEARCHER", "PHD_SCHOLAR", "MS_SCHOLAR"):
            exp_score += 4.0
        elif ptype == ProjectType.FYP:
            # Both Year 3 (6th-semester FYP registration) and Year 4 (7th/8th-semester execution) are eligible
            year_map = {4: 4.0, 3: 4.0, 2: 2.0, 1: 1.0}
            exp_score += year_map.get(candidate.academic_year, 1.5)
        else:
            year_map = {4: 4.0, 3: 3.5, 2: 2.5, 1: 1.5}
            exp_score += year_map.get(candidate.academic_year, 1.5)
        exp_score = min(cls.EXPERIENCE_WEIGHT, exp_score)

        # Total rule-based score
        total_score = round(skill_score + interest_score + role_score + avail_score + exp_score, 1)
        total_score = max(0.0, min(100.0, total_score))

        # Build human-readable transparent explanation
        explanation_parts = []
        if matching_skills:
            explanation_parts.append(
                f"Offers {len(matching_skills)} required skill(s) ({', '.join(matching_skills[:3])})"
            )
        if missing_skills_covered:
            explanation_parts.append(
                f"Fills critical team skill gap(s) ({', '.join(missing_skills_covered[:3])})"
            )
        if shared_interests:
            explanation_parts.append(
                f"Shares project domain interest(s) in {', '.join(shared_interests[:2])}"
            )
        if role_compatible and role_matches:
            explanation_parts.append(f"Prefers requested role '{role_matches[0]}'")
        elif role_compatible:
            explanation_parts.append("Has flexible role availability")

        if ptype == ProjectType.FYP:
            if proj_details.get("is_idfyp"):
                owner_prog = (getattr(getattr(project, "owner", None), "programme", None) or "").lower()
                cand_prog = (candidate.programme or "").lower()
                if owner_prog and cand_prog and owner_prog != cand_prog:
                    explanation_parts.append("Brings cross-discipline background for IDFYP")
            if cand_role == "UNDERGRAD" and 0 < candidate.academic_year < 3:
                explanation_parts.append("Note: GIKI FYP registration starts in 6th semester (Year 3)")
        elif ptype == ProjectType.RESEARCH and candidate.research_interests:
            explanation_parts.append("Has active research interests aligned with academic inquiry")
        elif ptype == ProjectType.HACKATHON and avail_score >= 12.0:
            explanation_parts.append("Strong availability for hackathon sprint pace")

        if not explanation_parts:
            explanation_parts.append("Potential general collaborator based on availability and academic profile")

        full_explanation = (
            f"Compatibility alignment: {'; '.join(explanation_parts)}. "
            f"(Score reflects rule-based alignment, not a guarantee of team performance)."
        )

        vis = getattr(candidate, "visibility", None)
        is_anon = (vis == ProfileVisibility.ANONYMOUS or getattr(vis, "value", None) == "ANONYMOUS")
        anon_prefix = {
            "FACULTY": "Anonymous Faculty",
            "PHD_SCHOLAR": "Anonymous PhD Scholar",
            "MS_SCHOLAR": "Anonymous MS Scholar",
            "RESEARCHER": "Anonymous Researcher",
        }.get(cand_role, "Anonymous Student")
        year_part = f", Year {candidate.academic_year}" if candidate.academic_year else ""
        display_name = (
            f"{anon_prefix} ({candidate.programme}{year_part})"
            if is_anon else candidate.display_name
        )

        return CandidateRecommendation(
            profile_id=candidate.id,
            display_name=display_name,
            contributor_role=cand_role,
            programme=candidate.programme,
            academic_year=candidate.academic_year,
            is_anonymous=is_anon,
            availability=candidate.availability or "Not specified",
            skills_offered=candidate.technical_skills or [],
            overall_score=total_score,
            score_breakdown={
                "skills_score": round(skill_score, 1),
                "interests_score": round(interest_score, 1),
                "role_score": round(role_score, 1),
                "availability_score": round(avail_score, 1),
                "experience_score": round(exp_score, 1),
            },
            shared_interests=shared_interests,
            matching_skills=matching_skills,
            missing_skills_covered=missing_skills_covered,
            matched_roles=role_matches,
            role_compatibility=role_compatible,
            availability_compatibility=avail_compatible,
            explanation=full_explanation,
        )

    @classmethod
    def calculate_fit(
        cls,
        candidate: StudentProfile,
        project: Project,
        existing_team: List[StudentProfile] = None,
    ) -> CandidateRecommendation:
        """Alias for evaluate_candidate_for_project for clean fit calculation."""
        return cls.evaluate_candidate_for_project(
            candidate=candidate,
            project=project,
            current_team_profiles=existing_team or [],
        )

    @classmethod
    def evaluate_project_for_student(
        cls,
        student: StudentProfile,
        project: Project,
    ) -> ProjectRecommendation:
        """
        Evaluate a project's alignment with a student seeking a team to join.
        """
        existing_team = [m.profile for m in (getattr(project, "members", None) or []) if getattr(m, "profile", None)]
        cand_rec = cls.evaluate_candidate_for_project(
            candidate=student,
            project=project,
            current_team_profiles=existing_team,
        )

        return ProjectRecommendation(
            project_id=project.id,
            project_title=project.title,
            project_type=getattr(project, "project_type", None) or ProjectType.GENERAL,
            details=dict(getattr(project, "details", None) or {}),
            domains=project.domains or [],
            required_skills=project.required_skills or [],
            preferred_roles=project.preferred_roles or [],
            overall_score=cand_rec.overall_score,
            score_breakdown=cand_rec.score_breakdown,
            shared_interests=cand_rec.shared_interests,
            matching_skills=cand_rec.matching_skills,
            skills_contributed=cand_rec.missing_skills_covered or cand_rec.matching_skills,
            role_compatibility=cand_rec.role_compatibility,
            explanation=cand_rec.explanation,
        )
