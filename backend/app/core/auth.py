"""
GIKI sign-in for GIKI Nexus (Google accounts on the institute domain).

Flow
----
1. The frontend shows Google's sign-in button (Google Identity Services) using
   GOOGLE_CLIENT_ID and receives a Google ID token ("credential").
2. POST /api/v1/auth/google sends that credential here. We verify it with
   Google, require a verified email on ALLOWED_EMAIL_DOMAIN (giki.edu.pk), and
   return our own signed session token.
3. The frontend sends `Authorization: Bearer <session token>` on API calls.
   A router dependency loads the user into `current_user` for the request.
4. Ownership checks accept either the resource's ownership key (as before) or
   a signed-in user whose email matches the profile's email.

Sign-in is off when GOOGLE_CLIENT_ID is empty; ownership keys keep working.
"""

import base64
import contextvars
import hashlib
import hmac
import json
import logging
import time
from dataclasses import dataclass
from typing import Callable, Optional

import httpx
from fastapi import Request

from backend.app.core.config import settings

logger = logging.getLogger(__name__)

GOOGLE_TOKENINFO_URL = "https://oauth2.googleapis.com/tokeninfo"
GOOGLE_ISSUERS = {"accounts.google.com", "https://accounts.google.com"}


class AuthError(Exception):
    """Sign-in failed (bad token, wrong domain, expired session)."""


@dataclass(frozen=True)
class AuthUser:
    email: str
    name: str
    expires_at: int


# ---------------------------------------------------------------------------
# Session tokens: base64url(json payload) + "." + base64url(HMAC-SHA256)
# ---------------------------------------------------------------------------

def _b64e(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _b64d(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _sign(payload_b64: str) -> str:
    digest = hmac.new(settings.SESSION_SECRET.encode(), payload_b64.encode(), hashlib.sha256).digest()
    return _b64e(digest)


def issue_session_token(email: str, name: str, now: Optional[float] = None) -> tuple[str, AuthUser]:
    now = time.time() if now is None else now
    user = AuthUser(
        email=email.strip().lower(),
        name=name.strip() or email,
        expires_at=int(now + settings.SESSION_TTL_HOURS * 3600),
    )
    payload = _b64e(json.dumps({"email": user.email, "name": user.name, "exp": user.expires_at}).encode())
    return f"{payload}.{_sign(payload)}", user


def verify_session_token(token: str, now: Optional[float] = None) -> AuthUser:
    try:
        payload_b64, signature = token.strip().split(".", 1)
    except ValueError:
        raise AuthError("Malformed session token.")
    if not hmac.compare_digest(signature, _sign(payload_b64)):
        raise AuthError("Invalid session token.")
    try:
        data = json.loads(_b64d(payload_b64))
    except Exception:
        raise AuthError("Malformed session token.")
    now = time.time() if now is None else now
    if int(data.get("exp", 0)) <= now:
        raise AuthError("Session expired. Please sign in again.")
    return AuthUser(email=data["email"], name=data.get("name") or data["email"], expires_at=int(data["exp"]))


# ---------------------------------------------------------------------------
# Google ID token verification
# ---------------------------------------------------------------------------

def _fetch_google_tokeninfo(credential: str) -> dict:
    """Ask Google to validate the ID token (signature, expiry) and return its claims."""
    try:
        resp = httpx.get(GOOGLE_TOKENINFO_URL, params={"id_token": credential}, timeout=10.0)
    except httpx.HTTPError as exc:
        logger.warning("Google tokeninfo request failed: %s", type(exc).__name__)
        raise AuthError("Could not reach Google to verify sign-in. Try again.")
    if resp.status_code != 200:
        raise AuthError("Google rejected this sign-in token.")
    return resp.json()


# Replaceable in tests so they don't call Google
tokeninfo_fetcher: Callable[[str], dict] = _fetch_google_tokeninfo


def verify_google_credential(credential: str) -> tuple[str, str]:
    """Return (email, name) for a valid Google ID token on the allowed domain."""
    if not settings.auth_enabled:
        raise AuthError("Sign-in is not configured on this server.")
    if not credential or not credential.strip():
        raise AuthError("Missing Google credential.")

    claims = tokeninfo_fetcher(credential.strip())
    if claims.get("aud") != settings.GOOGLE_CLIENT_ID:
        raise AuthError("This sign-in token was issued for a different app.")
    if claims.get("iss") not in GOOGLE_ISSUERS:
        raise AuthError("Unexpected sign-in token issuer.")
    if int(claims.get("exp", 0)) <= time.time():
        raise AuthError("Google sign-in token has expired.")

    email = (claims.get("email") or "").strip().lower()
    verified = str(claims.get("email_verified", "")).lower() == "true"
    if not email or not verified:
        raise AuthError("Your Google account email is not verified.")

    domain = settings.ALLOWED_EMAIL_DOMAIN
    if domain and not (claims.get("hd", "").lower() == domain and email.endswith("@" + domain)):
        raise AuthError(f"Please sign in with your @{domain} account.")
    return email, claims.get("name") or email


# ---------------------------------------------------------------------------
# Per-request current user
# ---------------------------------------------------------------------------

_current_user: contextvars.ContextVar[Optional[AuthUser]] = contextvars.ContextVar("current_user", default=None)


def get_current_user() -> Optional[AuthUser]:
    """The signed-in user for this request, or None."""
    return _current_user.get()


def set_current_user(user: Optional[AuthUser]) -> contextvars.Token:
    """Set the current user (used by the request dependency and by tests)."""
    return _current_user.set(user)


def user_from_request(request: Request) -> Optional[AuthUser]:
    header = request.headers.get("Authorization", "")
    if not header.lower().startswith("bearer "):
        return None
    try:
        return verify_session_token(header[7:])
    except AuthError:
        return None


async def load_session(request: Request) -> Optional[AuthUser]:
    """
    Router dependency. Must stay `async`: FastAPI runs async dependencies in the
    request's own context, so the value set here is visible to sync endpoints
    (which run in a worker thread with a copy of that context).
    """
    user = user_from_request(request)
    set_current_user(user)
    return user


def user_owns_email(email: Optional[str]) -> bool:
    """True when the signed-in user's email matches (case-insensitive)."""
    user = get_current_user()
    return bool(user and email and user.email == email.strip().lower())
