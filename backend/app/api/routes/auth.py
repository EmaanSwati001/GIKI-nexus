"""
GIKI sign-in endpoints. See backend/app/core/auth.py for the full flow.
"""

from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.core.auth import (
    AuthError,
    get_current_user,
    issue_session_token,
    load_session,
    verify_google_credential,
)
from backend.app.core.config import settings
from backend.app.database.session import get_db
from backend.app.services.teammate_service import TeammateService

router = APIRouter(prefix="/auth", tags=["Sign-in"], dependencies=[Depends(load_session)])
service = TeammateService()


class GoogleSignInRequest(BaseModel):
    credential: str = Field(..., min_length=10, description="Google ID token from Google Identity Services")


@router.get("/config", summary="Sign-in configuration for the frontend")
def auth_config() -> Dict[str, Any]:
    return {
        "enabled": settings.auth_enabled,
        "google_client_id": settings.GOOGLE_CLIENT_ID or None,
        "allowed_domain": settings.ALLOWED_EMAIL_DOMAIN or None,
        "require_sign_in": settings.auth_enabled and settings.REQUIRE_SIGN_IN,
    }


@router.post("/google", summary="Exchange a Google ID token for a GIKI Nexus session")
def sign_in_with_google(payload: GoogleSignInRequest) -> Dict[str, Any]:
    try:
        email, name = verify_google_credential(payload.credential)
    except AuthError as exc:
        status = 503 if not settings.auth_enabled else 401
        raise HTTPException(status_code=status, detail=str(exc))
    token, user = issue_session_token(email, name)
    return {"token": token, "email": user.email, "name": user.name, "expires_at": user.expires_at}


@router.get("/me", summary="Current signed-in user and their profiles")
def me(db: Session = Depends(get_db)) -> Dict[str, Any]:
    user = get_current_user()
    if not user:
        raise HTTPException(status_code=401, detail="Not signed in.")
    profiles = service.list_profiles_for_email(db, user.email)
    return {
        "email": user.email,
        "name": user.name,
        "expires_at": user.expires_at,
        "profiles": [
            {"id": p.id, "display_name": p.display_name, "is_active": p.is_active}
            for p in profiles
        ],
    }
