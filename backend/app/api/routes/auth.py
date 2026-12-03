"""
Account sign-in & password reset endpoints for GIKI Nexus.
Supports email + password registration, login, forgot/reset password, and password change.
"""

from datetime import datetime, timedelta, timezone
import logging
import secrets
from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.core.auth import (
    AuthError,
    get_current_user,
    hash_password,
    hash_reset_code,
    issue_session_token,
    load_session,
    normalize_email,
    send_reset_email,
    verify_google_credential,
    verify_password,
)
from backend.app.core.config import settings
from backend.app.database.session import get_db
from backend.app.models.teammates import PasswordResetToken, UserAccount
from backend.app.services.teammate_service import TeammateService

router = APIRouter(prefix="/auth", tags=["Sign-in"], dependencies=[Depends(load_session)])
service = TeammateService()
logger = logging.getLogger(__name__)


class GoogleSignInRequest(BaseModel):
    credential: str = Field(..., min_length=10, description="Google ID token from Google Identity Services")


class RegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: str = Field(..., min_length=5, max_length=150)
    password: str = Field(..., min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=150)
    password: str = Field(..., min_length=1, max_length=128)


class ForgotPasswordRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=150)


class ResetPasswordRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=150)
    reset_code: str = Field(..., min_length=4, max_length=32)
    new_password: str = Field(..., min_length=8, max_length=128)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., min_length=1, max_length=128)
    new_password: str = Field(..., min_length=8, max_length=128)


@router.get("/config", summary="Sign-in configuration for the frontend")
def auth_config() -> Dict[str, Any]:
    return {
        "enabled": settings.auth_enabled,
        "password_enabled": True,
        "smtp_configured": bool(settings.SMTP_HOST),
        "google_client_id": settings.GOOGLE_CLIENT_ID or None,
        "allowed_domain": settings.ALLOWED_EMAIL_DOMAIN or None,
        "require_sign_in": settings.REQUIRE_SIGN_IN,
    }


@router.post("/register", summary="Create a new email + password account")
def register_account(payload: RegisterRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    try:
        email = normalize_email(payload.email)
        pw_hash = hash_password(payload.password)
    except AuthError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    clean_name = payload.name.strip()
    if len(clean_name) < 2:
        raise HTTPException(status_code=400, detail="Please enter your full name (at least 2 characters).")

    existing = db.query(UserAccount).filter(UserAccount.email == email).first()
    if existing:
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists. Please log in or use Forgot Password.",
        )

    account = UserAccount(email=email, name=clean_name, password_hash=pw_hash, is_active=True)
    db.add(account)
    db.commit()
    db.refresh(account)

    token, user = issue_session_token(account.email, account.name)
    return {"token": token, "email": user.email, "name": user.name, "expires_at": user.expires_at}


@router.post("/login", summary="Sign in with email and password")
def login_account(payload: LoginRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    try:
        email = normalize_email(payload.email)
    except AuthError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    account = db.query(UserAccount).filter(UserAccount.email == email, UserAccount.is_active.is_(True)).first()
    if not account or not verify_password(payload.password, account.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    token, user = issue_session_token(account.email, account.name)
    return {"token": token, "email": user.email, "name": user.name, "expires_at": user.expires_at}


@router.post("/forgot-password", summary="Request a single-use password reset code")
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    try:
        email = normalize_email(payload.email)
    except AuthError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    account = db.query(UserAccount).filter(UserAccount.email == email, UserAccount.is_active.is_(True)).first()
    if not account:
        return {
            "status": "ok",
            "email_sent": bool(settings.SMTP_HOST),
            "message": "If an account exists for that email, a reset code has been issued.",
        }

    now = datetime.now(timezone.utc)
    # Invalidate any earlier unused reset tokens for this account
    db.query(PasswordResetToken).filter(
        PasswordResetToken.user_id == account.id,
        PasswordResetToken.used_at.is_(None),
    ).update({PasswordResetToken.used_at: now}, synchronize_session=False)

    code = secrets.token_hex(4).upper()  # 8-char hex code, 15-minute validity
    db.add(
        PasswordResetToken(
            user_id=account.id,
            token_hash=hash_reset_code(code),
            expires_at=now + timedelta(minutes=15),
        )
    )
    db.commit()

    sent = False
    if settings.SMTP_HOST:
        try:
            sent = send_reset_email(account.email, code)
        except Exception as exc:
            logger.warning("Failed to send password reset email: %s", type(exc).__name__)
            raise HTTPException(status_code=500, detail="Could not send reset email right now.")

    resp: Dict[str, Any] = {
        "status": "ok",
        "email_sent": sent,
        "message": (
            "A password reset code has been sent to your email."
            if sent
            else "Reset code generated (valid for 15 minutes)."
        ),
    }
    if not sent:
        # Local dev mode (no SMTP server configured): return code directly so users can test full flow
        resp["dev_reset_code"] = code
    return resp


@router.post("/reset-password", summary="Reset password using an active reset code")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    try:
        email = normalize_email(payload.email)
        new_hash = hash_password(payload.new_password)
    except AuthError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    account = db.query(UserAccount).filter(UserAccount.email == email, UserAccount.is_active.is_(True)).first()
    if not account:
        raise HTTPException(status_code=400, detail="Invalid or expired reset code.")

    code_hash = hash_reset_code(payload.reset_code)
    token_row = (
        db.query(PasswordResetToken)
        .filter(
            PasswordResetToken.user_id == account.id,
            PasswordResetToken.token_hash == code_hash,
            PasswordResetToken.used_at.is_(None),
        )
        .first()
    )
    now = datetime.now(timezone.utc)
    if not token_row:
        raise HTTPException(status_code=400, detail="Invalid or expired reset code.")

    expires_at = token_row.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at <= now:
        raise HTTPException(status_code=400, detail="This reset code has expired. Please request a new one.")

    account.password_hash = new_hash
    token_row.used_at = now
    db.commit()
    return {"status": "password_reset", "message": "Password updated successfully. You can now log in."}


@router.post("/change-password", summary="Change password for the currently signed-in account")
def change_password(payload: ChangePasswordRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    user = get_current_user()
    if not user:
        raise HTTPException(status_code=401, detail="Not signed in.")

    account = db.query(UserAccount).filter(UserAccount.email == user.email, UserAccount.is_active.is_(True)).first()
    if not account:
        raise HTTPException(status_code=404, detail="Account not found.")
    if not verify_password(payload.current_password, account.password_hash):
        raise HTTPException(status_code=401, detail="Current password is incorrect.")

    try:
        account.password_hash = hash_password(payload.new_password)
    except AuthError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    db.commit()
    return {"status": "password_changed", "message": "Password changed successfully."}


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
