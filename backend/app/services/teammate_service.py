"""
Teammate Finder Service for GIKI Nexus.
Manages student profiles, projects, privacy masking, consent-based contact workflows,
and coordinates with the explainable MatchingEngine.

OWNERSHIP ENFORCEMENT
=====================
All mutation methods accept an `owner_key` parameter.
The service validates it against the stored ownership_key using hmac.compare_digest.
A request signed in with GIKI sign-in (see backend/app/core/auth.py) also passes
when the signed-in email matches the profile's email (or the project owner's).
Raises PermissionError on mismatch — callers must map this to HTTP 403.

See backend/app/models/teammates.py for the full prototype authentication notice.
"""

import logging
from typing import List, Optional, Dict, Any
from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.app.core.auth import get_current_user, user_owns_email
from backend.app.models.teammates import (
    StudentProfile,
    Project,
    ProjectMember,
    ProjectInterest,
    ProjectFeedPost,
    ProjectFeedReply,
    ProjectFeedLike,
    ProjectFeedReplyLike,
    Notification,
    NotificationKind,
    ProfileVisibility,
    ContactPreference,
    ProjectStatus,
    ProjectType,
    InterestStatus,
    verify_ownership_key,
)
from backend.app.services.fyp_rules import (
    evaluate_fyp_compliance,
    validate_fyp_team_capacity,
)
from backend.app.schemas.teammates import (
    ProfileCreate,
    ProfileUpdate,
    ProfilePublicResponse,
    ProfilePrivateResponse,
    ProjectCreate,
    ProjectUpdate,
    ProjectResponse,
    ProjectCreateResponse,
    ProjectMemberResponse,
    InterestCreate,
    InterestResponse,
    InterestRespondRequest,
    CandidateRecommendation,
    ProjectRecommendation,
    FeedPostCreate,
    FeedReplyCreate,
    FeedPostResponse,
    FeedReplyResponse,
    FeedLinkedProject,
)
from backend.app.services.matching_service import MatchingEngine

logger = logging.getLogger(__name__)


class OwnershipError(PermissionError):
    """Raised when an operation is attempted without valid ownership credentials."""
    pass


class PaginatedResult(dict):
    """
    Pagination response dictionary supporting both JSON serialization and direct
    list-style iteration for test compatibility.
    """
    def __iter__(self):
        return iter(self.get("items", []))

    def __len__(self):
        return len(self.get("items", []))

    def __getitem__(self, key):
        if isinstance(key, int):
            return self.get("items", [])[key]
        return super().__getitem__(key)


class TeammateService:
    def __init__(self, db: Optional[Session] = None):
        self.db = db

    def _resolve_db(self, db: Optional[Session]) -> Session:
        session = db if isinstance(db, Session) else self.db
        if session is None:
            raise ValueError("No database session provided to TeammateService.")
        return session

    # ------------------------------------------------------------------
    # Ownership Verification
    # ------------------------------------------------------------------
    @staticmethod
    def _require_profile_ownership(profile: StudentProfile, owner_key: Optional[str]) -> None:
        """
        Verify that the caller owns the profile.
        Raises OwnershipError if the key is absent or incorrect.
        Uses constant-time comparison to prevent timing attacks.
        """
        if user_owns_email(profile.email):
            return  # Signed in with the profile's GIKI account
        if not verify_ownership_key(owner_key or "", profile.ownership_key):
            # Log at DEBUG only — do not log the provided key value
            logger.debug(
                "Ownership check failed for profile %s — key mismatch.", profile.id
            )
            raise OwnershipError(
                "Invalid or missing ownership key. "
                "Only the profile creator may perform this operation."
            )

    @staticmethod
    def _require_project_ownership(project: Project, owner_key: Optional[str]) -> None:
        """
        Verify that the caller owns the project.
        Raises OwnershipError if the key is absent or incorrect.
        """
        if project.owner and user_owns_email(project.owner.email):
            return  # Signed in as the project owner's GIKI account
        if not verify_ownership_key(owner_key or "", project.ownership_key):
            logger.debug(
                "Ownership check failed for project %s — key mismatch.", project.id
            )
            raise OwnershipError(
                "Invalid or missing ownership key. "
                "Only the project creator may perform this operation."
            )

    # ------------------------------------------------------------------
    # Privacy Masking Helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _anon_label(profile: StudentProfile) -> str:
        role = (getattr(profile, "contributor_role", "UNDERGRAD") or "UNDERGRAD").upper()
        prefix = {
            "FACULTY": "Anonymous Faculty",
            "PHD_SCHOLAR": "Anonymous PhD Scholar",
            "MS_SCHOLAR": "Anonymous MS Scholar",
            "RESEARCHER": "Anonymous Researcher",
        }.get(role, "Anonymous Student")
        year_part = f", Year {profile.academic_year}" if profile.academic_year else ""
        return f"{prefix} ({profile.programme}{year_part})"

    @staticmethod
    def _mask_display_name(profile: StudentProfile) -> str:
        """Return masked display name for anonymous profiles."""
        if profile.visibility == ProfileVisibility.ANONYMOUS:
            return TeammateService._anon_label(profile)
        return profile.display_name

    @staticmethod
    def format_public_profile(profile: StudentProfile) -> ProfilePublicResponse:
        """
        Convert a DB profile into a privacy-sanitized public response.
        - email is NEVER included.
        - ownership_key is NEVER included.
        - Anonymous profiles have display_name masked and bio suppressed.
        """
        is_anon = profile.visibility == ProfileVisibility.ANONYMOUS
        display_name = TeammateService._anon_label(profile) if is_anon else profile.display_name
        bio = None if is_anon else profile.bio

        return ProfilePublicResponse(
            id=profile.id,
            display_name=display_name,
            contributor_role=getattr(profile, "contributor_role", "UNDERGRAD") or "UNDERGRAD",
            programme=profile.programme,
            academic_year=profile.academic_year,
            technical_skills=profile.technical_skills or [],
            research_interests=profile.research_interests or [],
            preferred_domains=profile.preferred_domains or [],
            preferred_roles=profile.preferred_roles or [],
            availability=profile.availability,
            previous_experience=profile.previous_experience,
            bio=bio,
            project_ideas=profile.project_ideas,
            visibility=profile.visibility,
            contact_preference=profile.contact_preference,
            is_active=profile.is_active,
            is_anonymous=is_anon,
            created_at=profile.created_at,
            updated_at=profile.updated_at,
        )

    @staticmethod
    def format_project_response(project: Project) -> ProjectResponse:
        """
        Format project DB entity into schema response.
        ownership_key is NOT included. Anonymous member names are masked.
        """
        members = [
            ProjectMemberResponse(
                profile_id=m.profile_id,
                display_name=(
                    TeammateService._anon_label(m.profile)
                    if m.profile and m.profile.visibility == ProfileVisibility.ANONYMOUS
                    else (m.profile.display_name if m.profile else "Member")
                ),
                programme=m.profile.programme if m.profile else "Unknown",
                academic_year=m.profile.academic_year if m.profile else None,
                role=m.role,
                joined_at=m.joined_at,
            )
            for m in project.members
        ]

        owner_name = None
        if project.owner:
            owner_name = (
                TeammateService._anon_label(project.owner)
                if project.owner.visibility == ProfileVisibility.ANONYMOUS
                else project.owner.display_name
            )

        ptype = getattr(project, "project_type", None) or ProjectType.GENERAL
        details = dict(getattr(project, "details", None) or {})
        fyp_compliance = None
        if ptype == ProjectType.FYP:
            fyp_compliance = evaluate_fyp_compliance(
                current_member_count=len(project.members),
                additional_members_needed=project.additional_members_needed,
                details=details,
                member_years=[m.profile.academic_year for m in project.members if m.profile],
                member_programmes=[m.profile.programme for m in project.members if m.profile],
            )

        return ProjectResponse(
            id=project.id,
            owner_id=project.owner_id,
            owner_name=owner_name,
            title=project.title,
            description=project.description,
            project_type=ptype,
            details=details,
            fyp_compliance=fyp_compliance,
            domains=project.domains or [],
            required_skills=project.required_skills or [],
            preferred_roles=project.preferred_roles or [],
            additional_members_needed=project.additional_members_needed,
            status=project.status,
            members=members,
            created_at=project.created_at,
            updated_at=project.updated_at,
        )

    def format_interest_response(
        self,
        interest: ProjectInterest,
        viewer_id: Optional[str] = None,
    ) -> InterestResponse:
        """
        Format an interest record. Contact emails are revealed ONLY when status is APPROVED
        and the viewer is a direct participant (owner or applicant).
        Anonymous requester names are masked.
        """
        shared_email = None
        shared_phone = None
        submitted_email = None
        submitted_phone = None
        is_owner_view = bool(
            not viewer_id or (interest.project and viewer_id == interest.project.owner_id)
        )
        if is_owner_view:
            submitted_email = getattr(interest, "contact_email", None)
            submitted_phone = getattr(interest, "contact_phone", None)

        if interest.status == InterestStatus.APPROVED:
            if is_owner_view:
                # Owner sees applicant's email & WhatsApp phone unless applicant disabled contact sharing
                if interest.profile and interest.profile.contact_preference != ContactPreference.DISABLED:
                    shared_email = getattr(interest, "contact_email", None) or interest.profile.email
                    shared_phone = getattr(interest, "contact_phone", None) or getattr(interest.profile, "phone_number", None)
            elif viewer_id and viewer_id == interest.profile_id:
                # Applicant sees project owner's email & phone unless owner disabled contact sharing
                if (
                    interest.project
                    and interest.project.owner
                    and interest.project.owner.contact_preference != ContactPreference.DISABLED
                ):
                    shared_email = interest.project.owner.email
                    shared_phone = getattr(interest.project.owner, "phone_number", None)

        # Mask anonymous requester names
        requester_name = None
        if interest.profile:
            if interest.profile.visibility == ProfileVisibility.ANONYMOUS:
                requester_name = (
                    f"Anonymous Student ({interest.profile.programme}, "
                    f"Year {interest.profile.academic_year})"
                )
            else:
                requester_name = interest.profile.display_name

        return InterestResponse(
            id=interest.id,
            project_id=interest.project_id,
            project_title=interest.project.title if interest.project else None,
            profile_id=interest.profile_id,
            requester_name=requester_name,
            requester_programme=interest.profile.programme if interest.profile else None,
            proposed_role=interest.proposed_role,
            message=interest.message,
            contact_email=submitted_email,
            contact_phone=submitted_phone,
            status=interest.status,
            created_at=interest.created_at,
            updated_at=interest.updated_at,
            shared_contact_email=shared_email,
            shared_contact_phone=shared_phone,
        )

    # ------------------------------------------------------------------
    # Profile Management
    # ------------------------------------------------------------------
    def create_profile(self, db_or_data, data: Optional[ProfileCreate] = None) -> StudentProfile:
        """Create a new student profile. Returns DB object including ownership_key."""
        if isinstance(db_or_data, Session):
            db = db_or_data
            payload = data
        else:
            db = self._resolve_db(None)
            payload = db_or_data

        profile = StudentProfile(
            display_name=payload.display_name.strip(),
            email=payload.email.strip().lower(),
            contributor_role=(getattr(payload, "contributor_role", "UNDERGRAD") or "UNDERGRAD").strip().upper(),
            programme=payload.programme.strip(),
            academic_year=payload.academic_year,
            technical_skills=[s.strip() for s in payload.technical_skills if s.strip()],
            research_interests=[r.strip() for r in payload.research_interests if r.strip()],
            preferred_domains=[d.strip() for d in payload.preferred_domains if d.strip()],
            preferred_roles=[role.strip() for role in payload.preferred_roles if role.strip()],
            availability=payload.availability.strip(),
            previous_experience=payload.previous_experience.strip() if payload.previous_experience else None,
            bio=payload.bio.strip() if payload.bio else None,
            project_ideas=payload.project_ideas.strip() if payload.project_ideas else None,
            visibility=payload.visibility,
            contact_preference=payload.contact_preference,
            is_active=True,
        )
        db.add(profile)
        db.commit()
        db.refresh(profile)
        logger.info("Created student profile: %s", profile.id)
        return profile

    def get_profile(self, db_or_id, profile_id: Optional[str] = None) -> Optional[StudentProfile]:
        """Fetch raw profile DB record by ID."""
        if isinstance(db_or_id, Session):
            db = db_or_id
            pid = profile_id
        else:
            db = self._resolve_db(None)
            pid = db_or_id
        return db.query(StudentProfile).filter(StudentProfile.id == pid).first()

    def get_profile_by_id(self, profile_id: str, db: Optional[Session] = None) -> Optional[StudentProfile]:
        return self.get_profile(db or self.db, profile_id)

    def update_profile(
        self,
        db_or_id,
        profile_id_or_data=None,
        data: Optional[ProfileUpdate] = None,
        owner_key: Optional[str] = None,
    ) -> Optional[StudentProfile]:
        """Update a profile. Raises OwnershipError if key is wrong."""
        if isinstance(db_or_id, Session):
            db = db_or_id
            pid = profile_id_or_data
            payload = data
        else:
            db = self._resolve_db(None)
            pid = db_or_id
            payload = profile_id_or_data

        profile = self.get_profile(db, pid)
        if not profile:
            return None

        self._require_profile_ownership(profile, owner_key)

        update_dict = payload.model_dump(exclude_unset=True)
        for key, value in update_dict.items():
            if value is not None:
                if key in ["technical_skills", "research_interests", "preferred_domains", "preferred_roles"]:
                    value = [item.strip() for item in value if isinstance(item, str) and item.strip()]
                elif isinstance(value, str):
                    value = value.strip()
                setattr(profile, key, value)

        db.commit()
        db.refresh(profile)
        return profile

    def update_visibility(
        self,
        db_or_id,
        profile_id_or_vis=None,
        visibility=None,
        owner_key: Optional[str] = None,
    ) -> Optional[StudentProfile]:
        """Update visibility. Raises OwnershipError if key is wrong."""
        if isinstance(db_or_id, Session):
            db = db_or_id
            pid = profile_id_or_vis
            vis = visibility
        else:
            db = self._resolve_db(None)
            pid = db_or_id
            vis = profile_id_or_vis

        if hasattr(vis, "visibility"):
            vis = vis.visibility

        profile = self.get_profile(db, pid)
        if not profile:
            return None

        self._require_profile_ownership(profile, owner_key)

        profile.visibility = vis
        db.commit()
        db.refresh(profile)
        return profile

    def deactivate_profile(
        self,
        db_or_id,
        profile_id: Optional[str] = None,
        owner_key: Optional[str] = None,
    ) -> bool:
        """Deactivate profile. Raises OwnershipError if key is wrong."""
        if isinstance(db_or_id, Session):
            db = db_or_id
            pid = profile_id
        else:
            db = self._resolve_db(None)
            pid = db_or_id

        profile = self.get_profile(db, pid)
        if not profile:
            return False

        self._require_profile_ownership(profile, owner_key)

        profile.is_active = False
        db.commit()
        return True

    def delete_profile(
        self,
        db_or_id,
        profile_id: Optional[str] = None,
        owner_key: Optional[str] = None,
    ) -> bool:
        """Permanently delete a profile. Raises OwnershipError if key is wrong."""
        if isinstance(db_or_id, Session):
            db = db_or_id
            pid = profile_id
        else:
            db = self._resolve_db(None)
            pid = db_or_id

        profile = self.get_profile(db, pid)
        if not profile:
            return False

        self._require_profile_ownership(profile, owner_key)

        db.delete(profile)
        db.commit()
        return True

    def list_discoverable_profiles(
        self,
        db_or_first=None,
        programme: Optional[str] = None,
        academic_year: Optional[int] = None,
        skill: Optional[str] = None,
        domain: Optional[str] = None,
        role: Optional[str] = None,
        search: Optional[str] = None,
        skip: int = 0,
        limit: int = 50,
        contributor_role: Optional[str] = None,
    ) -> PaginatedResult:
        """List active PUBLIC/ANONYMOUS profiles. UNLISTED and inactive are always excluded."""
        db = db_or_first if isinstance(db_or_first, Session) else self._resolve_db(None)

        query = db.query(StudentProfile).filter(
            StudentProfile.is_active.is_(True),
            StudentProfile.visibility.in_([ProfileVisibility.PUBLIC, ProfileVisibility.ANONYMOUS]),
        )

        if isinstance(contributor_role, str) and contributor_role.strip():
            query = query.filter(
                func.upper(StudentProfile.contributor_role) == contributor_role.strip().upper()
            )
        if isinstance(programme, str) and programme.strip():
            query = query.filter(StudentProfile.programme.ilike(f"%{programme.strip()}%"))
        if isinstance(academic_year, int):
            query = query.filter(StudentProfile.academic_year == academic_year)

        profiles = query.all()

        if isinstance(skill, str) and skill.strip():
            s_clean = skill.strip().lower()
            profiles = [
                p for p in profiles
                if any(s_clean in (sk or "").lower() for sk in (p.technical_skills or []))
            ]
        if isinstance(domain, str) and domain.strip():
            d_clean = domain.strip().lower()
            profiles = [
                p for p in profiles
                if any(d_clean in (dm or "").lower() for dm in (p.preferred_domains or []))
                or any(d_clean in (ri or "").lower() for ri in (p.research_interests or []))
            ]
        if isinstance(role, str) and role.strip():
            r_clean = role.strip().lower()
            profiles = [
                p for p in profiles
                if any(r_clean in (ro or "").lower() for ro in (p.preferred_roles or []))
            ]
        if isinstance(search, str) and search.strip():
            q_clean = search.strip().lower()
            profiles = [
                p for p in profiles
                if (p.visibility == ProfileVisibility.PUBLIC and q_clean in p.display_name.lower())
                or q_clean in p.programme.lower()
                or (p.bio and q_clean in p.bio.lower())
                or any(q_clean in (sk or "").lower() for sk in (p.technical_skills or []))
                or any(q_clean in (dm or "").lower() for dm in (p.preferred_domains or []))
            ]

        total = len(profiles)
        skip_val = skip if isinstance(skip, int) else 0
        limit_val = limit if isinstance(limit, int) else 50
        paginated = profiles[skip_val : skip_val + limit_val]
        items = [self.format_public_profile(p) for p in paginated]

        return PaginatedResult({"total": total, "skip": skip_val, "limit": limit_val, "items": items})

    # ------------------------------------------------------------------
    # Project Management
    # ------------------------------------------------------------------
    def create_project(
        self,
        db_or_data,
        data: Optional[ProjectCreate] = None,
        owner_key: Optional[str] = None,
    ) -> Project:
        """
        Create a project and add the creator as Project Lead.
        Requires the owner profile's ownership key, so nobody can create a
        project under someone else's profile.
        """
        if isinstance(db_or_data, Session):
            db = db_or_data
            payload = data
        else:
            db = self._resolve_db(None)
            payload = db_or_data

        owner = self._resolve_feed_author(db, payload.owner_id, owner_key)

        project_type = getattr(payload, "project_type", None) or ProjectType.GENERAL
        details = dict(getattr(payload, "details", None) or {})
        if project_type == ProjectType.FYP:
            validate_fyp_team_capacity(
                current_member_count=1,
                additional_members_needed=payload.additional_members_needed,
                details=details,
            )

        project = Project(
            owner_id=owner.id,
            title=payload.title.strip(),
            description=payload.description.strip(),
            project_type=project_type,
            details=details,
            domains=[d.strip() for d in payload.domains if d.strip()],
            required_skills=[s.strip() for s in payload.required_skills if s.strip()],
            preferred_roles=[r.strip() for r in payload.preferred_roles if r.strip()],
            additional_members_needed=payload.additional_members_needed,
            status=ProjectStatus.OPEN,
        )
        db.add(project)
        db.flush()

        lead_member = ProjectMember(
            project_id=project.id,
            profile_id=owner.id,
            role="Project Lead",
        )
        db.add(lead_member)
        db.commit()
        db.refresh(project)
        logger.info("Created project: %s ('%s')", project.id, project.title)
        return project

    def get_project(self, db_or_id, project_id: Optional[str] = None) -> Optional[Project]:
        if isinstance(db_or_id, Session):
            db = db_or_id
            pid = project_id
        else:
            db = self._resolve_db(None)
            pid = db_or_id
        return db.query(Project).filter(Project.id == pid).first()

    def get_project_by_id(self, project_id: str, db: Optional[Session] = None) -> Optional[Project]:
        return self.get_project(db or self.db, project_id)

    def update_project(
        self,
        db_or_id,
        project_id_or_data=None,
        data: Optional[ProjectUpdate] = None,
        owner_key: Optional[str] = None,
    ) -> Optional[Project]:
        """Update project details. Raises OwnershipError if key is wrong."""
        if isinstance(db_or_id, Session):
            db = db_or_id
            pid = project_id_or_data
            payload = data
        else:
            db = self._resolve_db(None)
            pid = db_or_id
            payload = project_id_or_data

        proj = self.get_project(db, pid)
        if not proj:
            return None

        self._require_project_ownership(proj, owner_key)

        update_dict = payload.model_dump(exclude_unset=True)
        next_type = update_dict.get("project_type") or getattr(proj, "project_type", ProjectType.GENERAL)
        next_needed = (
            update_dict["additional_members_needed"]
            if update_dict.get("additional_members_needed") is not None
            else proj.additional_members_needed
        )
        next_details = (
            dict(update_dict["details"])
            if update_dict.get("details") is not None
            else dict(proj.details or {})
        )
        if next_type == ProjectType.FYP:
            validate_fyp_team_capacity(
                current_member_count=len(proj.members),
                additional_members_needed=next_needed,
                details=next_details,
            )

        for key, value in update_dict.items():
            if value is not None:
                if key in ["domains", "required_skills", "preferred_roles"]:
                    value = [item.strip() for item in value if isinstance(item, str) and item.strip()]
                elif key == "details":
                    value = dict(value)
                elif isinstance(value, str):
                    value = value.strip()
                setattr(proj, key, value)

        db.commit()
        db.refresh(proj)
        return proj

    def close_project(
        self,
        db_or_id,
        project_id: Optional[str] = None,
        owner_key: Optional[str] = None,
    ) -> Optional[Project]:
        """Close recruitment. Raises OwnershipError if key is wrong."""
        if isinstance(db_or_id, Session):
            db = db_or_id
            pid = project_id
        else:
            db = self._resolve_db(None)
            pid = db_or_id

        proj = self.get_project(db, pid)
        if not proj:
            return None

        self._require_project_ownership(proj, owner_key)

        proj.status = ProjectStatus.CLOSED
        proj.additional_members_needed = 0
        db.commit()
        db.refresh(proj)
        return proj

    def delete_project(
        self,
        db_or_id,
        project_id: Optional[str] = None,
        owner_key: Optional[str] = None,
    ) -> bool:
        """Permanently delete a project. Raises OwnershipError if key is wrong."""
        if isinstance(db_or_id, Session):
            db = db_or_id
            pid = project_id
        else:
            db = self._resolve_db(None)
            pid = db_or_id

        proj = self.get_project(db, pid)
        if not proj:
            return False

        self._require_project_ownership(proj, owner_key)

        db.delete(proj)
        db.commit()
        return True

    def list_projects(
        self,
        db_or_first=None,
        domain: Optional[str] = None,
        skill: Optional[str] = None,
        role: Optional[str] = None,
        project_type: Optional[ProjectType] = None,
        status: Optional[ProjectStatus] = ProjectStatus.OPEN,
        status_filter: Optional[ProjectStatus] = None,
        search: Optional[str] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> PaginatedResult:
        """List projects with optional filtering."""
        db = db_or_first if isinstance(db_or_first, Session) else self._resolve_db(None)

        query = db.query(Project)
        effective_status = status_filter if status_filter is not None else status
        if effective_status and hasattr(effective_status, "value"):
            query = query.filter(Project.status == effective_status)
        if project_type and hasattr(project_type, "value"):
            query = query.filter(Project.project_type == project_type)

        projects = query.order_by(Project.created_at.desc()).all()

        if isinstance(domain, str) and domain.strip():
            d_clean = domain.strip().lower()
            projects = [p for p in projects if any(d_clean in (dm or "").lower() for dm in (p.domains or []))]
        if isinstance(skill, str) and skill.strip():
            s_clean = skill.strip().lower()
            projects = [p for p in projects if any(s_clean in (sk or "").lower() for sk in (p.required_skills or []))]
        if isinstance(role, str) and role.strip():
            r_clean = role.strip().lower()
            projects = [p for p in projects if any(r_clean in (ro or "").lower() for ro in (p.preferred_roles or []))]
        if isinstance(search, str) and search.strip():
            q_clean = search.strip().lower()
            def _matches_search(p: Project) -> bool:
                if q_clean in p.title.lower() or q_clean in p.description.lower():
                    return True
                if any(q_clean in (dm or "").lower() for dm in (p.domains or [])):
                    return True
                if any(q_clean in (sk or "").lower() for sk in (p.required_skills or [])):
                    return True
                det = p.details or {}
                for v in det.values():
                    if isinstance(v, str) and q_clean in v.lower():
                        return True
                    if isinstance(v, list) and any(isinstance(x, str) and q_clean in x.lower() for x in v):
                        return True
                return False
            projects = [p for p in projects if _matches_search(p)]

        total = len(projects)
        skip_val = skip if isinstance(skip, int) else 0
        limit_val = limit if isinstance(limit, int) else 50
        paginated = projects[skip_val : skip_val + limit_val]
        items = [self.format_project_response(p) for p in paginated]

        return PaginatedResult({"total": total, "skip": skip_val, "limit": limit_val, "items": items})

    # ------------------------------------------------------------------
    # Explainable Recommendations
    # ------------------------------------------------------------------
    def recommend_candidates_for_project(
        self,
        db_or_id,
        project_id: Optional[str] = None,
        limit: int = 20,
    ) -> List[CandidateRecommendation]:
        """
        Rank candidates for an open project.
        Excludes current team members, inactive profiles, and UNLISTED profiles.
        """
        if isinstance(db_or_id, Session):
            db = db_or_id
            pid = project_id
        else:
            db = self._resolve_db(None)
            pid = db_or_id

        project = self.get_project(db, pid)
        if not project:
            return []

        current_member_ids = {m.profile_id for m in project.members}
        current_team_profiles = [m.profile for m in project.members if m.profile]

        candidates = db.query(StudentProfile).filter(
            StudentProfile.is_active.is_(True),
            StudentProfile.visibility.in_([ProfileVisibility.PUBLIC, ProfileVisibility.ANONYMOUS]),
            StudentProfile.id.notin_(current_member_ids),
        ).all()

        recommendations = [
            MatchingEngine.evaluate_candidate_for_project(
                candidate=cand,
                project=project,
                current_team_profiles=current_team_profiles,
            )
            for cand in candidates
        ]

        recommendations.sort(key=lambda r: r.overall_score, reverse=True)
        return recommendations[:limit]

    def recommend_projects_for_student(
        self,
        db_or_id,
        profile_id: Optional[str] = None,
        limit: int = 20,
    ) -> List[ProjectRecommendation]:
        """
        Rank open projects for a student seeking a team.
        Excludes projects the student is already on and all non-OPEN projects.
        """
        if isinstance(db_or_id, Session):
            db = db_or_id
            pid = profile_id
        else:
            db = self._resolve_db(None)
            pid = db_or_id

        student = self.get_profile(db, pid)
        if not student:
            return []

        existing_project_ids = {m.project_id for m in student.team_memberships}

        projects = db.query(Project).filter(
            Project.status == ProjectStatus.OPEN,
            Project.id.notin_(existing_project_ids),
        ).all()

        recommendations = [
            MatchingEngine.evaluate_project_for_student(student=student, project=proj)
            for proj in projects
        ]

        recommendations.sort(key=lambda r: r.overall_score, reverse=True)
        return recommendations[:limit]

    # ------------------------------------------------------------------
    # Interest & Consent-Based Contact Workflow
    # ------------------------------------------------------------------
    def express_interest(
        self,
        db_or_id,
        project_id_or_data=None,
        data: Optional[InterestCreate] = None,
        owner_key: Optional[str] = None,
    ) -> ProjectInterest:
        """
        Submit expression of interest. Contact emails remain hidden until approved.
        Requires the applicant profile's ownership key: approval reveals the
        applicant's email, so only the applicant may apply on their own behalf.
        """
        if isinstance(db_or_id, Session):
            db = db_or_id
            pid = project_id_or_data
            payload = data
        else:
            db = self._resolve_db(None)
            pid = db_or_id
            payload = project_id_or_data

        project = self.get_project(db, pid)
        if not project:
            raise ValueError(f"Project '{pid}' not found.")
        if project.status != ProjectStatus.OPEN:
            raise ValueError("Recruitment is closed for this project.")

        student = self._resolve_feed_author(db, payload.profile_id, owner_key)

        already_member = db.query(ProjectMember).filter(
            ProjectMember.project_id == pid,
            ProjectMember.profile_id == student.id,
        ).first()
        if already_member:
            raise ValueError("You are already a member of this project.")

        existing = db.query(ProjectInterest).filter(
            ProjectInterest.project_id == pid,
            ProjectInterest.profile_id == student.id,
            ProjectInterest.status.in_([InterestStatus.PENDING, InterestStatus.APPROVED]),
        ).first()
        if existing:
            raise ValueError("You have already submitted interest for this project.")

        interest = ProjectInterest(
            project_id=pid,
            profile_id=student.id,
            proposed_role=payload.proposed_role.strip() if payload.proposed_role else None,
            message=payload.message.strip() if payload.message else None,
            contact_email=payload.contact_email.strip() if getattr(payload, "contact_email", None) else None,
            contact_phone=payload.contact_phone.strip() if getattr(payload, "contact_phone", None) else None,
            status=InterestStatus.PENDING,
        )
        db.add(interest)
        db.flush()
        self._notify(
            db, project.owner_id, NotificationKind.INTEREST_RECEIVED,
            f"{self._public_name(student)} wants to join \"{project.title}\".",
            project_id=project.id, interest_id=interest.id,
        )
        db.commit()
        db.refresh(interest)
        return interest

    def list_project_interests(
        self,
        db_or_id,
        project_id: Optional[str] = None,
        owner_key: Optional[str] = None,
    ) -> List[InterestResponse]:
        """
        List interest requests for a project.
        Requires the project owner_key to view applicant details.
        """
        if isinstance(db_or_id, Session):
            db = db_or_id
            pid = project_id
        else:
            db = self._resolve_db(None)
            pid = db_or_id

        project = self.get_project(db, pid)
        if not project:
            return []

        self._require_project_ownership(project, owner_key)

        interests = (
            db.query(ProjectInterest)
            .filter(ProjectInterest.project_id == pid)
            .order_by(ProjectInterest.created_at.desc())
            .all()
        )

        return [self.format_interest_response(item, viewer_id=project.owner_id) for item in interests]

    def list_profile_interests(
        self,
        db_or_id,
        profile_id: Optional[str] = None,
        owner_key: Optional[str] = None,
    ) -> List[InterestResponse]:
        """
        List interest requests submitted by a student profile.
        Requires the profile owner_key so applicants can track status and see approved owner emails.
        """
        if isinstance(db_or_id, Session):
            db = db_or_id
            pid = profile_id
        else:
            db = self._resolve_db(None)
            pid = db_or_id

        profile = self.get_profile(db, pid)
        if not profile:
            return []

        self._require_profile_ownership(profile, owner_key)

        interests = (
            db.query(ProjectInterest)
            .filter(ProjectInterest.profile_id == pid)
            .order_by(ProjectInterest.created_at.desc())
            .all()
        )
        return [self.format_interest_response(item, viewer_id=profile.id) for item in interests]

    def respond_to_interest(
        self,
        db_or_id,
        interest_id_or_status=None,
        new_status=None,
        owner_id: Optional[str] = None,
        response_data=None,
        owner_key: Optional[str] = None,
    ) -> Optional[ProjectInterest]:
        """
        Approve or reject an interest request.
        Only the project owner (verified by ownership_key) may call this.
        On approval: candidate is added as project member; contact emails are unlocked.
        """
        if isinstance(db_or_id, Session):
            db = db_or_id
            iid = interest_id_or_status
            target_status = new_status
        else:
            db = self._resolve_db(None)
            iid = db_or_id
            if response_data is not None:
                target_status = getattr(response_data, "target_status", None) or getattr(response_data, "action", None) or getattr(response_data, "status", None)
            elif interest_id_or_status is not None:
                target_status = interest_id_or_status
            else:
                target_status = new_status

        interest = db.query(ProjectInterest).filter(ProjectInterest.id == iid).first()
        if not interest:
            return None

        # Enforce project ownership
        self._require_project_ownership(interest.project, owner_key)

        if target_status == InterestStatus.PENDING:
            raise ValueError("Cannot set interest status back to PENDING.")
        if target_status not in (InterestStatus.APPROVED, InterestStatus.REJECTED):
            raise ValueError("Respond with APPROVED or REJECTED.")

        # Decisions are final: an approved member can't be silently "rejected"
        # (which left them on the team), and a rejection can't be flipped later.
        if interest.status != InterestStatus.PENDING:
            raise ValueError(
                f"This interest request has already been {interest.status.value.lower()}."
            )

        project = interest.project
        if target_status == InterestStatus.APPROVED and project.status != ProjectStatus.OPEN:
            raise ValueError("Recruitment is closed for this project. Reopen it to approve more members.")

        interest.status = target_status

        if target_status == InterestStatus.APPROVED:
            is_member = db.query(ProjectMember).filter(
                ProjectMember.project_id == interest.project_id,
                ProjectMember.profile_id == interest.profile_id,
            ).first()
            if not is_member:
                if getattr(project, "project_type", None) == ProjectType.FYP:
                    validate_fyp_team_capacity(
                        current_member_count=len(project.members) + 1,
                        additional_members_needed=0,
                        details=project.details,
                    )
                member = ProjectMember(
                    project_id=interest.project_id,
                    profile_id=interest.profile_id,
                    role=interest.proposed_role or "Collaborator",
                )
                db.add(member)
                if project.additional_members_needed > 0:
                    project.additional_members_needed -= 1
            self._notify(
                db, interest.profile_id, NotificationKind.INTEREST_APPROVED,
                f"You were approved to join \"{project.title}\". Contact details are now shared.",
                project_id=project.id, interest_id=interest.id,
            )
            # Team is full: stop recruiting automatically
            if project.additional_members_needed == 0 and project.status == ProjectStatus.OPEN:
                project.status = ProjectStatus.CLOSED
                self._notify(
                    db, project.owner_id, NotificationKind.PROJECT_FILLED,
                    f"\"{project.title}\" is full, so recruitment was closed automatically.",
                    project_id=project.id,
                )
        else:
            self._notify(
                db, interest.profile_id, NotificationKind.INTEREST_REJECTED,
                f"Your request to join \"{project.title}\" was declined.",
                project_id=project.id, interest_id=interest.id,
            )

        db.commit()
        db.refresh(interest)
        return interest

    # ------------------------------------------------------------------
    # Withdrawing interest & leaving / removing members
    # ------------------------------------------------------------------
    def withdraw_interest(
        self, db: Session, interest_id: str, owner_key: Optional[str] = None
    ) -> Optional[ProjectInterest]:
        """Applicant cancels a PENDING request. Requires the applicant's profile key."""
        interest = db.query(ProjectInterest).filter(ProjectInterest.id == interest_id).first()
        if not interest:
            return None
        self._require_profile_ownership(interest.profile, owner_key)
        if interest.status != InterestStatus.PENDING:
            raise ValueError(
                f"Only pending requests can be withdrawn; this one is {interest.status.value.lower()}."
            )
        interest.status = InterestStatus.WITHDRAWN
        self._notify(
            db, interest.project.owner_id, NotificationKind.INTEREST_WITHDRAWN,
            f"{self._public_name(interest.profile)} withdrew their request to join \"{interest.project.title}\".",
            project_id=interest.project_id, interest_id=interest.id,
        )
        db.commit()
        db.refresh(interest)
        return interest

    def remove_member(
        self, db: Session, project_id: str, profile_id: str, owner_key: Optional[str] = None
    ) -> Optional[Project]:
        """
        Remove a team member. Allowed for the project owner (project key) or for the
        member themselves (their profile key) to leave. The owner can't be removed.
        Frees one open slot.
        """
        project = self.get_project(db, project_id)
        if not project:
            return None
        member = db.query(ProjectMember).filter(
            ProjectMember.project_id == project_id,
            ProjectMember.profile_id == profile_id,
        ).first()
        if not member:
            raise LookupError(f"Profile '{profile_id}' is not a member of this project.")
        if profile_id == project.owner_id:
            raise ValueError("The project owner can't be removed. Delete or close the project instead.")

        leaving_self = False
        try:
            self._require_project_ownership(project, owner_key)
        except OwnershipError:
            # Not the owner: allow the member to leave with their own profile key
            self._require_profile_ownership(member.profile, owner_key)
            leaving_self = True

        member_name = self._public_name(member.profile)
        db.delete(member)
        project.additional_members_needed = min(10, project.additional_members_needed + 1)
        if leaving_self:
            self._notify(
                db, project.owner_id, NotificationKind.MEMBER_LEFT,
                f"{member_name} left \"{project.title}\".", project_id=project.id,
            )
        else:
            self._notify(
                db, profile_id, NotificationKind.MEMBER_REMOVED,
                f"You were removed from \"{project.title}\".", project_id=project.id,
            )
        db.commit()
        db.refresh(project)
        return project

    # ------------------------------------------------------------------
    # Notifications
    # ------------------------------------------------------------------
    @staticmethod
    def _public_name(profile: Optional[StudentProfile]) -> str:
        if not profile:
            return "A contributor"
        if profile.visibility == ProfileVisibility.ANONYMOUS:
            return TeammateService._anon_label(profile)
        return profile.display_name

    @staticmethod
    def _notify(
        db: Session,
        profile_id: str,
        kind: NotificationKind,
        message: str,
        project_id: Optional[str] = None,
        interest_id: Optional[str] = None,
    ) -> None:
        """Queue an in-app notification; committed with the caller's transaction."""
        db.add(Notification(
            profile_id=profile_id, kind=kind, message=message,
            project_id=project_id, interest_id=interest_id,
        ))

    def list_notifications(
        self, db: Session, profile_id: str, owner_key: Optional[str] = None,
        unread_only: bool = False, limit: int = 50,
    ) -> Optional[Dict[str, Any]]:
        profile = self.get_profile(db, profile_id)
        if not profile:
            return None
        self._require_profile_ownership(profile, owner_key)
        base = db.query(Notification).filter(Notification.profile_id == profile_id)
        unread_count = base.filter(Notification.is_read.is_(False)).count()
        query = base.filter(Notification.is_read.is_(False)) if unread_only else base
        items = query.order_by(Notification.created_at.desc()).limit(limit).all()
        return {"unread_count": unread_count, "items": items}

    def mark_notifications_read(
        self, db: Session, profile_id: str, ids: Optional[List[str]] = None,
        owner_key: Optional[str] = None,
    ) -> Optional[int]:
        """Mark the given notifications (or all) as read. Returns how many changed."""
        profile = self.get_profile(db, profile_id)
        if not profile:
            return None
        self._require_profile_ownership(profile, owner_key)
        query = db.query(Notification).filter(
            Notification.profile_id == profile_id, Notification.is_read.is_(False)
        )
        if ids is not None:
            query = query.filter(Notification.id.in_(ids))
        changed = query.update({Notification.is_read: True}, synchronize_session=False)
        db.commit()
        return changed

    def list_profiles_for_email(self, db: Session, email: str) -> List[StudentProfile]:
        """Profiles registered with this email (used for signed-in 'my profiles')."""
        return (
            db.query(StudentProfile)
            # Exact match: ilike would treat "_" in emails as a wildcard
            .filter(func.lower(StudentProfile.email) == email.strip().lower())
            .order_by(StudentProfile.created_at.desc())
            .all()
        )

    # ------------------------------------------------------------------
    # Project Feed (Twitter / Threads-style stream)
    # ------------------------------------------------------------------
    @staticmethod
    def _author_display(profile: Optional[StudentProfile]) -> tuple:
        if not profile:
            return "GIKI Member", "Community", 0
        role = (getattr(profile, "contributor_role", "UNDERGRAD") or "UNDERGRAD").upper()
        role_badge = {
            "FACULTY": f"Faculty · {profile.programme}",
            "PHD_SCHOLAR": f"PhD Scholar · {profile.programme}",
            "MS_SCHOLAR": f"MS Scholar · {profile.programme}",
            "RESEARCHER": f"Researcher · {profile.programme}",
        }.get(role, profile.programme)
        if profile.visibility == ProfileVisibility.ANONYMOUS:
            return (
                TeammateService._anon_label(profile),
                role_badge,
                profile.academic_year,
            )
        return profile.display_name, role_badge, profile.academic_year

    def _resolve_feed_author(
        self,
        db: Session,
        author_profile_id: str,
        owner_key: Optional[str] = None,
    ) -> StudentProfile:
        if author_profile_id == "auto":
            user = get_current_user()
            if not user:
                raise OwnershipError("Please sign in or select a student profile to post or reply.")
            existing = [p for p in self.list_profiles_for_email(db, user.email) if p.is_active]
            if existing:
                return existing[0]
            starter = StudentProfile(
                display_name=user.name or user.email.split("@")[0],
                email=user.email,
                programme="Computer Science",
                academic_year=3,
                availability="flexible",
                visibility=ProfileVisibility.PUBLIC,
                contact_preference=ContactPreference.UPON_REQUEST,
                is_active=True,
            )
            db.add(starter)
            db.flush()
            return starter

        author = self.get_profile(db, author_profile_id)
        if not author or not author.is_active:
            raise ValueError(f"Active student profile '{author_profile_id}' not found.")
        self._require_profile_ownership(author, owner_key)
        return author

    def format_feed_reply(
        self,
        reply: ProjectFeedReply,
        voter_key: Optional[str] = None,
        db: Optional[Session] = None,
    ) -> FeedReplyResponse:
        name, prog, year = self._author_display(reply.author)
        liked = False
        if isinstance(voter_key, str) and voter_key.strip() and db is not None:
            liked = (
                db.query(ProjectFeedReplyLike)
                .filter(
                    ProjectFeedReplyLike.reply_id == reply.id,
                    ProjectFeedReplyLike.voter_key == voter_key.strip(),
                )
                .first()
                is not None
            )
        return FeedReplyResponse(
            id=reply.id,
            post_id=reply.post_id,
            author_profile_id=reply.author_profile_id,
            author_name=name,
            author_programme=prog,
            author_year=year,
            content=reply.content,
            likes_count=reply.likes_count or 0,
            liked_by_me=liked,
            created_at=reply.created_at,
        )

    def format_feed_post(
        self,
        post: ProjectFeedPost,
        voter_key: Optional[str] = None,
        db: Optional[Session] = None,
    ) -> FeedPostResponse:
        name, prog, year = self._author_display(post.author)
        linked = None
        if post.project:
            det = post.project.details or {}
            linked = FeedLinkedProject(
                id=post.project.id,
                title=post.project.title,
                project_type=post.project.project_type or ProjectType.GENERAL,
                status=post.project.status,
                additional_members_needed=post.project.additional_members_needed,
                required_skills=(post.project.required_skills or [])[:5],
                is_idfyp=bool(det.get("is_idfyp")),
            )

        liked = False
        if isinstance(voter_key, str) and voter_key.strip() and db is not None:
            liked = (
                db.query(ProjectFeedLike)
                .filter(
                    ProjectFeedLike.post_id == post.id,
                    ProjectFeedLike.voter_key == voter_key.strip(),
                )
                .first()
                is not None
            )

        replies = list(post.replies or [])
        preview = [self.format_feed_reply(r, voter_key=voter_key, db=db) for r in replies[:2]]

        return FeedPostResponse(
            id=post.id,
            author_profile_id=post.author_profile_id,
            author_name=name,
            author_programme=prog,
            author_year=year,
            project_id=post.project_id,
            linked_project=linked,
            project_type=post.project_type or ProjectType.GENERAL,
            post_kind=post.post_kind or "SHOWCASE",
            content=post.content,
            tags=post.tags or [],
            likes_count=post.likes_count or 0,
            replies_count=len(replies),
            liked_by_me=liked,
            replies_preview=preview,
            created_at=post.created_at,
        )

    def create_feed_post(
        self,
        db: Session,
        payload: FeedPostCreate,
        owner_key: Optional[str] = None,
    ) -> ProjectFeedPost:
        author = self._resolve_feed_author(db, payload.author_profile_id, owner_key)

        project_id = payload.project_id.strip() if payload.project_id else None
        project_type = payload.project_type or ProjectType.GENERAL
        if project_id:
            proj = self.get_project(db, project_id)
            if not proj:
                raise ValueError(f"Linked project '{project_id}' not found.")
            if proj.project_type:
                project_type = proj.project_type

        clean_tags = []
        for t in payload.tags or []:
            tag = (t or "").strip().lstrip("#")
            if tag and tag not in clean_tags:
                clean_tags.append(tag[:40])

        post = ProjectFeedPost(
            author_profile_id=author.id,
            project_id=project_id,
            project_type=project_type,
            post_kind=payload.post_kind,
            content=payload.content.strip(),
            tags=clean_tags[:8],
            likes_count=0,
        )
        db.add(post)
        db.commit()
        db.refresh(post)
        return post

    def list_feed_posts(
        self,
        db: Session,
        project_type: Optional[ProjectType] = None,
        post_kind: Optional[str] = None,
        search: Optional[str] = None,
        tag: Optional[str] = None,
        sort: str = "latest",
        voter_key: Optional[str] = None,
        skip: int = 0,
        limit: int = 20,
    ) -> PaginatedResult:
        query = db.query(ProjectFeedPost)
        if project_type and hasattr(project_type, "value"):
            query = query.filter(ProjectFeedPost.project_type == project_type)
        if post_kind and post_kind.strip():
            query = query.filter(ProjectFeedPost.post_kind == post_kind.strip().upper())

        if sort == "popular":
            query = query.order_by(ProjectFeedPost.likes_count.desc(), ProjectFeedPost.created_at.desc())
        else:
            query = query.order_by(ProjectFeedPost.created_at.desc())

        posts = query.all()

        if tag and tag.strip():
            t_clean = tag.strip().lstrip("#").lower()
            posts = [
                p for p in posts
                if any(t_clean == (tg or "").lower() for tg in (p.tags or []))
            ]

        if search and search.strip():
            q = search.strip().lower()
            def _match(p: ProjectFeedPost) -> bool:
                if q in p.content.lower():
                    return True
                if any(q in (tg or "").lower() for tg in (p.tags or [])):
                    return True
                if p.author and p.author.visibility != ProfileVisibility.ANONYMOUS and q in p.author.display_name.lower():
                    return True
                if p.project and q in p.project.title.lower():
                    return True
                return False
            posts = [p for p in posts if _match(p)]

        total = len(posts)
        paginated = posts[skip : skip + limit]
        items = [self.format_feed_post(p, voter_key=voter_key, db=db) for p in paginated]
        return PaginatedResult({"total": total, "skip": skip, "limit": limit, "items": items})

    def delete_feed_post(
        self,
        db: Session,
        post_id: str,
        owner_key: Optional[str] = None,
    ) -> bool:
        post = db.query(ProjectFeedPost).filter(ProjectFeedPost.id == post_id).first()
        if not post:
            return False
        self._require_profile_ownership(post.author, owner_key)
        db.delete(post)
        db.commit()
        return True

    def toggle_feed_like(
        self,
        db: Session,
        post_id: str,
        voter_key: str,
    ) -> Optional[Dict[str, Any]]:
        post = db.query(ProjectFeedPost).filter(ProjectFeedPost.id == post_id).first()
        if not post:
            return None
        clean_voter = voter_key.strip()
        existing = (
            db.query(ProjectFeedLike)
            .filter(ProjectFeedLike.post_id == post_id, ProjectFeedLike.voter_key == clean_voter)
            .first()
        )
        if existing:
            db.delete(existing)
            post.likes_count = max(0, (post.likes_count or 0) - 1)
            liked = False
        else:
            db.add(ProjectFeedLike(post_id=post_id, voter_key=clean_voter))
            post.likes_count = (post.likes_count or 0) + 1
            liked = True
            snippet = (post.content or "")[:60].strip()
            self._notify(
                db,
                post.author_profile_id,
                NotificationKind.POST_LIKED,
                f"Someone liked your post: \"{snippet}{'…' if len(post.content or '') > 60 else ''}\"",
                project_id=post.project_id,
            )
        db.commit()
        db.refresh(post)
        return {"post_id": post.id, "liked": liked, "likes_count": post.likes_count}

    def list_feed_replies(
        self, db: Session, post_id: str, voter_key: Optional[str] = None
    ) -> Optional[List[FeedReplyResponse]]:
        post = db.query(ProjectFeedPost).filter(ProjectFeedPost.id == post_id).first()
        if not post:
            return None
        replies = (
            db.query(ProjectFeedReply)
            .filter(ProjectFeedReply.post_id == post_id)
            .order_by(ProjectFeedReply.created_at.asc())
            .all()
        )
        return [self.format_feed_reply(r, voter_key=voter_key, db=db) for r in replies]

    def create_feed_reply(
        self,
        db: Session,
        post_id: str,
        payload: FeedReplyCreate,
        owner_key: Optional[str] = None,
    ) -> Optional[ProjectFeedReply]:
        post = db.query(ProjectFeedPost).filter(ProjectFeedPost.id == post_id).first()
        if not post:
            return None
        author = self._resolve_feed_author(db, payload.author_profile_id, owner_key)

        reply = ProjectFeedReply(
            post_id=post_id,
            author_profile_id=author.id,
            content=payload.content.strip(),
            likes_count=0,
        )
        db.add(reply)
        if post.author_profile_id and post.author_profile_id != author.id:
            preview = (reply.content or "")[:80].strip()
            self._notify(
                db,
                post.author_profile_id,
                NotificationKind.POST_COMMENTED,
                f"{self._public_name(author)} commented on your post: \"{preview}{'…' if len(reply.content or '') > 80 else ''}\"",
                project_id=post.project_id,
            )
        db.commit()
        db.refresh(reply)
        return reply

    def toggle_reply_like(
        self,
        db: Session,
        reply_id: str,
        voter_key: str,
    ) -> Optional[Dict[str, Any]]:
        reply = db.query(ProjectFeedReply).filter(ProjectFeedReply.id == reply_id).first()
        if not reply:
            return None
        clean_voter = voter_key.strip()
        existing = (
            db.query(ProjectFeedReplyLike)
            .filter(
                ProjectFeedReplyLike.reply_id == reply_id,
                ProjectFeedReplyLike.voter_key == clean_voter,
            )
            .first()
        )
        if existing:
            db.delete(existing)
            reply.likes_count = max(0, (reply.likes_count or 0) - 1)
            liked = False
        else:
            db.add(ProjectFeedReplyLike(reply_id=reply_id, voter_key=clean_voter))
            reply.likes_count = (reply.likes_count or 0) + 1
            liked = True
        db.commit()
        db.refresh(reply)
        return {"reply_id": reply.id, "liked": liked, "likes_count": reply.likes_count}

    def delete_feed_reply(
        self,
        db: Session,
        reply_id: str,
        owner_key: Optional[str] = None,
    ) -> bool:
        reply = db.query(ProjectFeedReply).filter(ProjectFeedReply.id == reply_id).first()
        if not reply:
            return False
        self._require_profile_ownership(reply.author, owner_key)
        db.delete(reply)
        db.commit()
        return True
