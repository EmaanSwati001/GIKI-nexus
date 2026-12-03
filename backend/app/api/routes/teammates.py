"""
REST API routes for GIKI Nexus Student Project Teammate Finder (Module B).
Provides voluntary student profiles, project recruiting, explainable matching,
privacy controls, and consent-based contact workflows.

PROTOTYPE AUTHENTICATION NOTICE
================================
Mutation endpoints (PUT, PATCH, POST /deactivate, DELETE, POST /close,
POST /interests/respond) require an X-Ownership-Key header containing the
ownership key issued at resource creation. Acting *as* a profile
(POST /projects with owner_id, POST /projects/{id}/interest with profile_id)
requires that profile's ownership key.

This is NOT institutional authentication. See backend/app/models/teammates.py
for the full prototype authentication notice.
"""

import logging
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, Header, status
from sqlalchemy.orm import Session

from backend.app.core.auth import get_current_user, load_session
from backend.app.core.config import settings
from backend.app.database.session import get_db
from backend.app.services.teammate_service import TeammateService, OwnershipError
from backend.app.services.fyp_rules import FYP_HANDBOOK_RULES
from backend.app.models.teammates import (
    ProfileVisibility,
    ProjectStatus,
    ProjectType,
    InterestStatus,
)
from backend.app.schemas.teammates import (
    ProfileCreate,
    ProfileUpdate,
    ProfileVisibilityUpdate,
    ProfilePublicResponse,
    ProfilePrivateResponse,
    ProjectCreate,
    ProjectUpdate,
    ProjectResponse,
    ProjectCreateResponse,
    InterestCreate,
    InterestResponse,
    InterestRespondRequest,
    CandidateRecommendation,
    ProjectRecommendation,
    NotificationListResponse,
    NotificationMarkReadRequest,
    FeedPostCreate,
    FeedReplyCreate,
    FeedLikeRequest,
    FeedPostResponse,
    FeedReplyResponse,
)

# load_session reads an optional `Authorization: Bearer <token>` (GIKI sign-in);
# ownership checks then also accept the signed-in owner.
router = APIRouter(prefix="/teammates", tags=["Teammate Finder"], dependencies=[Depends(load_session)])
service = TeammateService()
logger = logging.getLogger(__name__)


def _ownership_error_to_http(exc: OwnershipError) -> HTTPException:
    """Convert an OwnershipError to a 403 HTTP response without leaking key details."""
    return HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail=str(exc),
    )


# -------------------------------------------------------------------------
# Student Profile Endpoints
# -------------------------------------------------------------------------

@router.post(
    "/profiles",
    response_model=ProfilePrivateResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create student profile",
    description=(
        "Create a new voluntary student profile. "
        "Returns a one-time ownership_key that must be stored securely by the creator. "
        "This key is required for all subsequent profile mutations."
    ),
)
def create_profile(
    data: ProfileCreate,
    db: Session = Depends(get_db),
) -> ProfilePrivateResponse:
    """Create a new voluntary student profile."""
    user = get_current_user()
    if settings.auth_enabled and settings.REQUIRE_SIGN_IN and not user:
        raise HTTPException(status_code=401, detail="Sign in with your GIKI account to create a profile.")
    if user:
        # Signed-in profiles always use the verified account email
        data = data.model_copy(update={"email": user.email})
    profile = service.create_profile(db, data)
    return ProfilePrivateResponse(
        id=profile.id,
        display_name=profile.display_name,
        email=profile.email,
        ownership_key=profile.ownership_key,
        contributor_role=getattr(profile, "contributor_role", "UNDERGRAD"),
        programme=profile.programme,
        academic_year=profile.academic_year,
        technical_skills=profile.technical_skills or [],
        research_interests=profile.research_interests or [],
        preferred_domains=profile.preferred_domains or [],
        preferred_roles=profile.preferred_roles or [],
        availability=profile.availability,
        previous_experience=profile.previous_experience,
        bio=profile.bio,
        project_ideas=profile.project_ideas,
        visibility=profile.visibility,
        contact_preference=profile.contact_preference,
        is_active=profile.is_active,
        is_anonymous=profile.visibility == ProfileVisibility.ANONYMOUS,
        created_at=profile.created_at,
        updated_at=profile.updated_at,
    )


@router.get(
    "/profiles",
    response_model=Dict[str, Any],
    summary="Discover active contributor profiles",
)
def list_profiles(
    contributor_role: Optional[str] = Query(None, description="Filter by role (UNDERGRAD, MS_SCHOLAR, PHD_SCHOLAR, FACULTY, RESEARCHER)"),
    programme: Optional[str] = Query(None, description="Filter by degree programme or department"),
    academic_year: Optional[int] = Query(None, ge=0, le=10, description="Filter by year"),
    skill: Optional[str] = Query(None, description="Filter by technical skill"),
    domain: Optional[str] = Query(None, description="Filter by domain interest"),
    role: Optional[str] = Query(None, description="Filter by preferred role"),
    search: Optional[str] = Query(None, description="Search keyword in bio/name/skills"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Retrieve discoverable contributor profiles. UNLISTED and inactive profiles are excluded."""
    return service.list_discoverable_profiles(
        db,
        contributor_role=contributor_role,
        programme=programme,
        academic_year=academic_year,
        skill=skill,
        domain=domain,
        role=role,
        search=search,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/profiles/{profile_id}",
    response_model=ProfilePublicResponse,
    summary="Get student profile (public view)",
)
def get_profile(
    profile_id: str,
    db: Session = Depends(get_db),
) -> ProfilePublicResponse:
    """
    Retrieve a public, privacy-sanitized profile view.
    - Email is never returned.
    - Anonymous profiles have display name masked and bio suppressed.
    """
    profile = service.get_profile(db, profile_id)
    if not profile or not profile.is_active:
        raise HTTPException(status_code=404, detail=f"Student profile '{profile_id}' not found.")
    return service.format_public_profile(profile)


@router.put(
    "/profiles/{profile_id}",
    response_model=ProfilePublicResponse,
    summary="Update student profile (owner only)",
)
def update_profile(
    profile_id: str,
    data: ProfileUpdate,
    x_ownership_key: Optional[str] = Header(None, alias="X-Ownership-Key"),
    db: Session = Depends(get_db),
) -> ProfilePublicResponse:
    """
    Update profile fields. Requires the X-Ownership-Key header issued at profile creation.
    Returns 403 if the key is missing or incorrect.
    """
    try:
        profile = service.update_profile(db, profile_id, data, owner_key=x_ownership_key)
    except OwnershipError as exc:
        raise _ownership_error_to_http(exc)
    if not profile:
        raise HTTPException(status_code=404, detail=f"Student profile '{profile_id}' not found.")
    return service.format_public_profile(profile)


@router.patch(
    "/profiles/{profile_id}/visibility",
    response_model=ProfilePublicResponse,
    summary="Update profile visibility (owner only)",
)
def update_visibility(
    profile_id: str,
    data: ProfileVisibilityUpdate,
    x_ownership_key: Optional[str] = Header(None, alias="X-Ownership-Key"),
    db: Session = Depends(get_db),
) -> ProfilePublicResponse:
    """
    Toggle visibility between PUBLIC, ANONYMOUS, and UNLISTED.
    Requires the X-Ownership-Key header. Returns 403 if key is wrong.
    """
    try:
        profile = service.update_visibility(db, profile_id, data.visibility, owner_key=x_ownership_key)
    except OwnershipError as exc:
        raise _ownership_error_to_http(exc)
    if not profile:
        raise HTTPException(status_code=404, detail=f"Student profile '{profile_id}' not found.")
    return service.format_public_profile(profile)


# Alias for test suite compatibility
update_profile_visibility = update_visibility


@router.post(
    "/profiles/{profile_id}/deactivate",
    summary="Deactivate student profile (owner only)",
)
def deactivate_profile(
    profile_id: str,
    x_ownership_key: Optional[str] = Header(None, alias="X-Ownership-Key"),
    db: Session = Depends(get_db),
) -> Dict[str, str]:
    """
    Deactivate profile, removing it from all public discovery.
    Requires the X-Ownership-Key header. Returns 403 if key is wrong.
    """
    try:
        success = service.deactivate_profile(db, profile_id, owner_key=x_ownership_key)
    except OwnershipError as exc:
        raise _ownership_error_to_http(exc)
    if not success:
        raise HTTPException(status_code=404, detail=f"Student profile '{profile_id}' not found.")
    return {"status": "deactivated", "profile_id": profile_id}


@router.delete(
    "/profiles/{profile_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete student profile (owner only)",
)
def delete_profile(
    profile_id: str,
    x_ownership_key: Optional[str] = Header(None, alias="X-Ownership-Key"),
    db: Session = Depends(get_db),
) -> Dict[str, str]:
    """
    Permanently delete a student profile.
    Requires the X-Ownership-Key header. Returns 403 if key is wrong.
    """
    try:
        success = service.delete_profile(db, profile_id, owner_key=x_ownership_key)
    except OwnershipError as exc:
        raise _ownership_error_to_http(exc)
    if not success:
        raise HTTPException(status_code=404, detail=f"Student profile '{profile_id}' not found.")
    return {"status": "deleted", "profile_id": profile_id}


# -------------------------------------------------------------------------
# Project & Team Endpoints
# -------------------------------------------------------------------------

@router.post(
    "/projects",
    response_model=ProjectCreateResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a project team",
    description=(
        "Create a new project. Requires the owner profile's X-Ownership-Key header. "
        "Returns a one-time project ownership_key that must be stored securely. "
        "Required for update, close, delete, and interest-approval operations."
    ),
)
def create_project(
    data: ProjectCreate,
    x_ownership_key: Optional[str] = Header(None, alias="X-Ownership-Key"),
    db: Session = Depends(get_db),
) -> ProjectCreateResponse:
    """
    Create a new project recruitment post with required skills and open roles.
    Requires the X-Ownership-Key of the owner_id profile (HTTP 403 otherwise).
    """
    try:
        project = service.create_project(db, data, owner_key=x_ownership_key)
    except OwnershipError as exc:
        raise _ownership_error_to_http(exc)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    proj_resp = service.format_project_response(project)
    return ProjectCreateResponse(
        **proj_resp.model_dump(),
        ownership_key=project.ownership_key,
    )


@router.get(
    "/fyp-rules",
    response_model=Dict[str, Any],
    summary="Get official GIKI FYP Handbook rules and rubric metadata",
)
def get_fyp_rules() -> Dict[str, Any]:
    """Return official GIKI FCSE FYP Handbook policies, team limits, assessments, and poster guidelines."""
    return FYP_HANDBOOK_RULES


@router.get(
    "/projects",
    response_model=Dict[str, Any],
    summary="List recruitment projects",
)
def list_projects(
    domain: Optional[str] = Query(None),
    skill: Optional[str] = Query(None),
    role: Optional[str] = Query(None),
    project_type: Optional[ProjectType] = Query(None, description="Filter by project category"),
    status: Optional[ProjectStatus] = Query(ProjectStatus.OPEN),
    search: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Retrieve recruiting projects looking for teammates."""
    return service.list_projects(
        db, domain=domain, skill=skill, role=role,
        project_type=project_type, status=status, search=search, skip=skip, limit=limit,
    )


@router.get(
    "/projects/{project_id}",
    response_model=ProjectResponse,
    summary="Get project details",
)
def get_project(
    project_id: str,
    db: Session = Depends(get_db),
) -> ProjectResponse:
    """Retrieve project details, required skills, and current team members."""
    project = service.get_project(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found.")
    return service.format_project_response(project)


@router.put(
    "/projects/{project_id}",
    response_model=ProjectResponse,
    summary="Update project details (owner only)",
)
def update_project(
    project_id: str,
    data: ProjectUpdate,
    x_ownership_key: Optional[str] = Header(None, alias="X-Ownership-Key"),
    db: Session = Depends(get_db),
) -> ProjectResponse:
    """Update project details or needed member count. Requires X-Ownership-Key."""
    try:
        project = service.update_project(db, project_id, data, owner_key=x_ownership_key)
    except OwnershipError as exc:
        raise _ownership_error_to_http(exc)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if not project:
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found.")
    return service.format_project_response(project)


@router.post(
    "/projects/{project_id}/close",
    response_model=ProjectResponse,
    summary="Close project recruitment (owner only)",
)
def close_project(
    project_id: str,
    x_ownership_key: Optional[str] = Header(None, alias="X-Ownership-Key"),
    db: Session = Depends(get_db),
) -> ProjectResponse:
    """Close recruitment for a project. Requires X-Ownership-Key."""
    try:
        project = service.close_project(db, project_id, owner_key=x_ownership_key)
    except OwnershipError as exc:
        raise _ownership_error_to_http(exc)
    if not project:
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found.")
    return service.format_project_response(project)


@router.delete(
    "/projects/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a project (owner only)",
)
def delete_project(
    project_id: str,
    x_ownership_key: Optional[str] = Header(None, alias="X-Ownership-Key"),
    db: Session = Depends(get_db),
):
    """Permanently delete a project. Requires X-Ownership-Key."""
    try:
        success = service.delete_project(db, project_id, owner_key=x_ownership_key)
    except OwnershipError as exc:
        raise _ownership_error_to_http(exc)
    if not success:
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found.")


# -------------------------------------------------------------------------
# Discovery & Explainable Recommendations Endpoints
# -------------------------------------------------------------------------

@router.get(
    "/discover",
    response_model=Dict[str, Any],
    summary="General discovery hub",
)
def discover_hub(
    query: Optional[str] = Query(None),
    skill: Optional[str] = Query(None),
    domain: Optional[str] = Query(None),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Unified discovery hub returning matching candidates and open projects."""
    profiles_res = service.list_discoverable_profiles(db, skill=skill, domain=domain, search=query, limit=10)
    projects_res = service.list_projects(db, skill=skill, domain=domain, search=query, limit=10)
    return {
        "candidates": profiles_res["items"],
        "projects": projects_res["items"],
        "total_candidates": profiles_res["total"],
        "total_projects": projects_res["total"],
    }


@router.get(
    "/projects/{project_id}/recommendations",
    response_model=List[CandidateRecommendation],
    summary="Explainable candidate recommendations for a project",
)
def recommend_candidates_for_project(
    project_id: str,
    limit: int = Query(20, ge=1, le=50),
    db: Session = Depends(get_db),
) -> List[CandidateRecommendation]:
    """
    Returns candidates ranked by transparent rule-based scoring.
    Does not include any email addresses or ownership keys in responses.
    """
    project = service.get_project(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found.")
    if project.status != ProjectStatus.OPEN:
        raise HTTPException(status_code=400, detail="Cannot generate recommendations for a closed project.")
    return service.recommend_candidates_for_project(db, project_id, limit=limit)


@router.get(
    "/profiles/{profile_id}/recommendations",
    response_model=List[ProjectRecommendation],
    summary="Explainable project recommendations for a student",
)
def recommend_projects_for_student(
    profile_id: str,
    limit: int = Query(20, ge=1, le=50),
    db: Session = Depends(get_db),
) -> List[ProjectRecommendation]:
    """Returns open project recommendations for a student seeking a team."""
    profile = service.get_profile(db, profile_id)
    if not profile or not profile.is_active:
        raise HTTPException(status_code=404, detail=f"Student profile '{profile_id}' not found.")
    return service.recommend_projects_for_student(db, profile_id, limit=limit)


# -------------------------------------------------------------------------
# Interest & Consent-Based Contact Workflow Endpoints
# -------------------------------------------------------------------------

@router.post(
    "/projects/{project_id}/interest",
    response_model=InterestResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Express interest in joining a project",
)
def express_interest(
    project_id: str,
    data: InterestCreate,
    x_ownership_key: Optional[str] = Header(None, alias="X-Ownership-Key"),
    db: Session = Depends(get_db),
) -> InterestResponse:
    """
    Submit an expression of interest to collaborate on a project.
    Requires the X-Ownership-Key of the applicant profile (HTTP 403 otherwise),
    since approval reveals the applicant's email to the project owner.
    Contact emails are NOT revealed until the project owner explicitly approves.
    """
    try:
        interest = service.express_interest(db, project_id, data, owner_key=x_ownership_key)
    except OwnershipError as exc:
        raise _ownership_error_to_http(exc)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return service.format_interest_response(interest, viewer_id=None)


@router.get(
    "/profiles/{profile_id}/interests",
    response_model=List[InterestResponse],
    summary="View interest requests sent by a student profile (owner only)",
)
def list_profile_interests(
    profile_id: str,
    x_ownership_key: Optional[str] = Header(None, alias="X-Ownership-Key"),
    db: Session = Depends(get_db),
) -> List[InterestResponse]:
    """
    Applicant view of their own submitted collaboration requests.
    Requires profile X-Ownership-Key. Reveals project owner email only upon APPROVED status.
    """
    profile = service.get_profile(db, profile_id)
    if not profile:
        raise HTTPException(status_code=404, detail=f"Student profile '{profile_id}' not found.")
    try:
        return service.list_profile_interests(db, profile_id, owner_key=x_ownership_key)
    except OwnershipError as exc:
        raise _ownership_error_to_http(exc)


@router.get(
    "/projects/{project_id}/interests",
    response_model=List[InterestResponse],
    summary="View interest requests for project (owner only)",
)
def list_project_interests(
    project_id: str,
    x_ownership_key: Optional[str] = Header(None, alias="X-Ownership-Key"),
    db: Session = Depends(get_db),
) -> List[InterestResponse]:
    """
    Project owner view of candidates who expressed interest.
    Requires X-Ownership-Key to prevent unauthorized snooping on applicants.
    """
    project = service.get_project(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found.")
    try:
        return service.list_project_interests(db, project_id, owner_key=x_ownership_key)
    except OwnershipError as exc:
        raise _ownership_error_to_http(exc)


@router.post(
    "/interests/{interest_id}/respond",
    response_model=InterestResponse,
    summary="Approve or reject collaboration request (project owner only)",
)
def respond_to_interest(
    interest_id: str,
    data: InterestRespondRequest,
    x_ownership_key: Optional[str] = Header(None, alias="X-Ownership-Key"),
    db: Session = Depends(get_db),
) -> InterestResponse:
    """
    Project owner approves or rejects an interest request.
    Requires X-Ownership-Key matching the project (not the applicant's profile).
    Upon approval, contact emails are mutually revealed to both parties.
    Returns 403 if key is wrong. Returns 400 if action is invalid.
    """
    try:
        action = data.validated_action()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    try:
        interest = service.respond_to_interest(db, interest_id, action, owner_key=x_ownership_key)
    except OwnershipError as exc:
        raise _ownership_error_to_http(exc)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    if not interest:
        raise HTTPException(status_code=404, detail=f"Interest request '{interest_id}' not found.")

    # Reveal applicant's email to the owner side of the response
    return service.format_interest_response(interest, viewer_id=interest.project.owner_id)



# -------------------------------------------------------------------------
# Withdraw, Leave/Remove Member, and Notifications
# -------------------------------------------------------------------------

@router.post(
    "/interests/{interest_id}/withdraw",
    response_model=InterestResponse,
    summary="Withdraw a pending interest request (applicant only)",
)
def withdraw_interest(
    interest_id: str,
    x_ownership_key: Optional[str] = Header(None, alias="X-Ownership-Key"),
    db: Session = Depends(get_db),
) -> InterestResponse:
    """Cancel your own PENDING request. Requires the applicant's profile key."""
    try:
        interest = service.withdraw_interest(db, interest_id, owner_key=x_ownership_key)
    except OwnershipError as exc:
        raise _ownership_error_to_http(exc)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if not interest:
        raise HTTPException(status_code=404, detail=f"Interest request '{interest_id}' not found.")
    return service.format_interest_response(interest, viewer_id=interest.profile_id)


@router.delete(
    "/projects/{project_id}/members/{profile_id}",
    response_model=ProjectResponse,
    summary="Remove a team member (owner) or leave a team (member)",
)
def remove_member(
    project_id: str,
    profile_id: str,
    x_ownership_key: Optional[str] = Header(None, alias="X-Ownership-Key"),
    db: Session = Depends(get_db),
) -> ProjectResponse:
    """
    The project owner removes a member with the project key, or a member leaves
    with their own profile key. Frees one open slot. The owner can't be removed.
    """
    try:
        project = service.remove_member(db, project_id, profile_id, owner_key=x_ownership_key)
    except OwnershipError as exc:
        raise _ownership_error_to_http(exc)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if not project:
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found.")
    return service.format_project_response(project)


@router.get(
    "/profiles/{profile_id}/notifications",
    response_model=NotificationListResponse,
    summary="List a profile's notifications (owner only)",
)
def list_notifications(
    profile_id: str,
    unread_only: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    x_ownership_key: Optional[str] = Header(None, alias="X-Ownership-Key"),
    db: Session = Depends(get_db),
) -> NotificationListResponse:
    try:
        result = service.list_notifications(
            db, profile_id, owner_key=x_ownership_key, unread_only=unread_only, limit=limit
        )
    except OwnershipError as exc:
        raise _ownership_error_to_http(exc)
    if result is None:
        raise HTTPException(status_code=404, detail=f"Student profile '{profile_id}' not found.")
    return NotificationListResponse.model_validate(result, from_attributes=True)


@router.post(
    "/profiles/{profile_id}/notifications/read",
    summary="Mark notifications as read (owner only)",
)
def mark_notifications_read(
    profile_id: str,
    data: NotificationMarkReadRequest,
    x_ownership_key: Optional[str] = Header(None, alias="X-Ownership-Key"),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    try:
        changed = service.mark_notifications_read(db, profile_id, ids=data.ids, owner_key=x_ownership_key)
    except OwnershipError as exc:
        raise _ownership_error_to_http(exc)
    if changed is None:
        raise HTTPException(status_code=404, detail=f"Student profile '{profile_id}' not found.")
    return {"marked_read": changed}


# -------------------------------------------------------------------------
# Project Feed (Twitter / Threads-style stream)
# -------------------------------------------------------------------------

@router.get(
    "/feed",
    response_model=Dict[str, Any],
    summary="List project feed posts (Twitter/Threads style)",
)
def list_feed_posts(
    project_type: Optional[ProjectType] = Query(None),
    post_kind: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    tag: Optional[str] = Query(None),
    sort: str = Query("latest", pattern="^(latest|popular)$"),
    voter_key: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=50),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    return service.list_feed_posts(
        db,
        project_type=project_type,
        post_kind=post_kind,
        search=search,
        tag=tag,
        sort=sort,
        voter_key=voter_key,
        skip=skip,
        limit=limit,
    )


@router.post(
    "/feed",
    response_model=FeedPostResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a project feed post",
)
def create_feed_post(
    data: FeedPostCreate,
    x_ownership_key: Optional[str] = Header(None, alias="X-Ownership-Key"),
    db: Session = Depends(get_db),
) -> FeedPostResponse:
    try:
        post = service.create_feed_post(db, data, owner_key=x_ownership_key)
    except OwnershipError as exc:
        raise _ownership_error_to_http(exc)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return service.format_feed_post(post, voter_key=data.author_profile_id, db=db)


@router.delete(
    "/feed/{post_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete a project feed post (author only)",
)
def delete_feed_post(
    post_id: str,
    x_ownership_key: Optional[str] = Header(None, alias="X-Ownership-Key"),
    db: Session = Depends(get_db),
) -> Dict[str, str]:
    try:
        deleted = service.delete_feed_post(db, post_id, owner_key=x_ownership_key)
    except OwnershipError as exc:
        raise _ownership_error_to_http(exc)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Feed post '{post_id}' not found.")
    return {"status": "deleted", "post_id": post_id}


@router.post(
    "/feed/{post_id}/like",
    summary="Toggle like on a project feed post",
)
def toggle_feed_like(
    post_id: str,
    data: FeedLikeRequest,
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    res = service.toggle_feed_like(db, post_id, data.voter_key)
    if res is None:
        raise HTTPException(status_code=404, detail=f"Feed post '{post_id}' not found.")
    return res


@router.get(
    "/feed/{post_id}/replies",
    response_model=List[FeedReplyResponse],
    summary="List replies on a project feed post",
)
def list_feed_replies(
    post_id: str,
    voter_key: Optional[str] = Query(None),
    db: Session = Depends(get_db),
) -> List[FeedReplyResponse]:
    replies = service.list_feed_replies(db, post_id, voter_key=voter_key)
    if replies is None:
        raise HTTPException(status_code=404, detail=f"Feed post '{post_id}' not found.")
    return replies


@router.post(
    "/feed/{post_id}/replies",
    response_model=FeedReplyResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Reply to a project feed post",
)
def create_feed_reply(
    post_id: str,
    data: FeedReplyCreate,
    x_ownership_key: Optional[str] = Header(None, alias="X-Ownership-Key"),
    db: Session = Depends(get_db),
) -> FeedReplyResponse:
    try:
        reply = service.create_feed_reply(db, post_id, data, owner_key=x_ownership_key)
    except OwnershipError as exc:
        raise _ownership_error_to_http(exc)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if reply is None:
        raise HTTPException(status_code=404, detail=f"Feed post '{post_id}' not found.")
    return service.format_feed_reply(reply, voter_key=reply.author_profile_id, db=db)


@router.post(
    "/feed/replies/{reply_id}/like",
    summary="Toggle like on a comment/reply",
)
def toggle_feed_reply_like(
    reply_id: str,
    data: FeedLikeRequest,
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    res = service.toggle_reply_like(db, reply_id, data.voter_key)
    if res is None:
        raise HTTPException(status_code=404, detail=f"Reply '{reply_id}' not found.")
    return res


@router.delete(
    "/feed/replies/{reply_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete a comment/reply (author only)",
)
def delete_feed_reply(
    reply_id: str,
    x_ownership_key: Optional[str] = Header(None, alias="X-Ownership-Key"),
    db: Session = Depends(get_db),
) -> Dict[str, str]:
    try:
        deleted = service.delete_feed_reply(db, reply_id, owner_key=x_ownership_key)
    except OwnershipError as exc:
        raise _ownership_error_to_http(exc)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Reply '{reply_id}' not found.")
    return {"status": "deleted", "reply_id": reply_id}
