import hashlib
import secrets
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from fastapi import Response
from pwdlib import PasswordHash
from pwdlib.exceptions import PwdlibError
from pwdlib.hashers.argon2 import Argon2Hasher

from app.core.config import Settings

ACCESS_COOKIE_NAME = "wellnest_access"
REFRESH_COOKIE_NAME = "wellnest_refresh"
CSRF_COOKIE_NAME = "wellnest_csrf"
REFRESH_COOKIE_PATH = "/api/v1/auth"

_password_hasher = PasswordHash((Argon2Hasher(),))


def hash_password(password: str) -> str:
    """Hash a plaintext password using Argon2id."""
    return _password_hasher.hash(password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored Argon2id hash."""
    if not plain_password or not password_hash:
        return False
    try:
        return _password_hasher.verify(plain_password, password_hash)
    except (PwdlibError, ValueError, TypeError):
        return False


def create_access_token(
    *,
    user_id: uuid.UUID,
    session_id: uuid.UUID,
    settings: Settings,
) -> str:
    """Create a short-lived HS256 JWT access token bound to a user session."""
    now = datetime.now(UTC)
    expires_at = now + timedelta(minutes=settings.access_token_expire_minutes)
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "sid": str(session_id),
        "jti": str(uuid.uuid4()),
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    return jwt.encode(payload, settings.secret_key, algorithm="HS256")


def decode_access_token(
    token: str,
    settings: Settings,
    *,
    verify_exp: bool = True,
) -> dict[str, Any]:
    """Decode and validate an HS256 access JWT, returning claims or raising ValueError."""
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=["HS256"],
            options={"verify_exp": verify_exp},
        )
    except jwt.PyJWTError as exc:
        raise ValueError("Invalid or expired access token.") from exc

    if payload.get("type") != "access":
        raise ValueError("Invalid token type.")

    try:
        uuid.UUID(str(payload.get("sub", "")))
        uuid.UUID(str(payload.get("sid", "")))
    except ValueError as exc:
        raise ValueError("Malformed token subject or session identifier.") from exc

    return payload


def generate_refresh_token() -> str:
    """Generate a high-entropy opaque refresh token secret."""
    return secrets.token_urlsafe(48)


def hash_refresh_token(raw_token: str) -> str:
    """Return the SHA-256 hex digest of an opaque refresh token."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def set_csrf_cookie(response: Response, *, csrf_token: str, settings: Settings) -> None:
    """Set the JS-readable double-submit CSRF cookie."""
    response.set_cookie(
        key=CSRF_COOKIE_NAME,
        value=csrf_token,
        httponly=False,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        path="/",
        domain=settings.cookie_domain or None,
    )


def set_auth_cookies(
    response: Response,
    *,
    access_token: str,
    refresh_token: str,
    csrf_token: str,
    settings: Settings,
) -> None:
    """Set access, refresh, and CSRF cookies according to Phase 0 cookie spec."""
    domain = settings.cookie_domain or None
    response.set_cookie(
        key=ACCESS_COOKIE_NAME,
        value=access_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        path="/",
        max_age=settings.access_token_expire_minutes * 60,
        domain=domain,
    )
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=refresh_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        path=REFRESH_COOKIE_PATH,
        max_age=settings.refresh_token_expire_days * 86400,
        domain=domain,
    )
    set_csrf_cookie(response, csrf_token=csrf_token, settings=settings)


def clear_auth_cookies(response: Response, settings: Settings) -> None:
    """Clear access, refresh, and CSRF cookies."""
    domain = settings.cookie_domain or None
    response.delete_cookie(
        key=ACCESS_COOKIE_NAME,
        path="/",
        domain=domain,
        secure=settings.cookie_secure,
        httponly=True,
        samesite=settings.cookie_samesite,
    )
    response.delete_cookie(
        key=REFRESH_COOKIE_NAME,
        path=REFRESH_COOKIE_PATH,
        domain=domain,
        secure=settings.cookie_secure,
        httponly=True,
        samesite=settings.cookie_samesite,
    )
    response.delete_cookie(
        key=CSRF_COOKIE_NAME,
        path="/",
        domain=domain,
        secure=settings.cookie_secure,
        httponly=False,
        samesite=settings.cookie_samesite,
    )
