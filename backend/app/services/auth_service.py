import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from fastapi import status
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.csrf import generate_csrf_token
from app.core.security import (
    create_access_token,
    decode_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.models.user import RefreshToken, User, UserSession
from app.schemas.auth import ChangePasswordRequest, LoginRequest, RegisterRequest


class AuthServiceError(Exception):
    """Domain error raised by authentication or account password operations."""

    def __init__(
        self,
        detail: str,
        *,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        clear_cookies: bool = False,
    ) -> None:
        super().__init__(detail)
        self.detail = detail
        self.status_code = status_code
        self.clear_cookies = clear_cookies


class EmailAlreadyExistsError(AuthServiceError):
    def __init__(self, detail: str = "An account with this email already exists.") -> None:
        super().__init__(detail, status_code=status.HTTP_409_CONFLICT)


class InvalidCredentialsError(AuthServiceError):
    def __init__(self, detail: str = "Invalid email or password.") -> None:
        super().__init__(detail, status_code=status.HTTP_401_UNAUTHORIZED)


class InvalidRefreshTokenError(AuthServiceError):
    def __init__(self, detail: str = "Invalid or expired refresh token.") -> None:
        super().__init__(
            detail,
            status_code=status.HTTP_401_UNAUTHORIZED,
            clear_cookies=True,
        )


class TokenReuseDetectedError(AuthServiceError):
    def __init__(
        self, detail: str = "Refresh token reuse detected. Session revoked."
    ) -> None:
        super().__init__(
            detail,
            status_code=status.HTTP_401_UNAUTHORIZED,
            clear_cookies=True,
        )


class IncorrectPasswordError(AuthServiceError):
    def __init__(self, detail: str = "Current password is incorrect.") -> None:
        super().__init__(detail, status_code=status.HTTP_400_BAD_REQUEST)


@dataclass(frozen=True)
class AuthTokens:
    """Newly minted session tokens and associated user."""

    user: User
    access_token: str
    refresh_token: str
    csrf_token: str


def _create_session_tokens(
    db: Session,
    *,
    user: User,
    settings: Settings,
) -> AuthTokens:
    now = datetime.now(UTC)
    session_expires_at = now + timedelta(days=settings.refresh_token_expire_days)
    session = UserSession(
        id=uuid.uuid4(),
        user_id=user.id,
        expires_at=session_expires_at,
    )
    raw_refresh = generate_refresh_token()
    refresh_record = RefreshToken(
        id=uuid.uuid4(),
        session_id=session.id,
        user_id=user.id,
        token_hash=hash_refresh_token(raw_refresh),
        parent_token_id=None,
        replaced_by_token_id=None,
        expires_at=session_expires_at,
    )
    db.add(session)
    db.flush()
    db.add(refresh_record)
    db.commit()


def demo_login_user(db: Session, settings: Settings) -> AuthTokens:
    """Sign into or create a real PostgreSQL demo user account for presentation walkthroughs."""
    demo_email = "demo@wellnest.app"
    user = db.scalar(select(User).where(User.email == demo_email))
    if user is None:
        user = User(
            id=uuid.uuid4(),
            email=demo_email,
            password_hash=hash_password(uuid.uuid4().hex + "A1"),
            display_name="Demo Explorer",
            timezone="UTC",
            theme_preference="system",
            is_active=True,
        )
        db.add(user)
        db.flush()
    elif not user.is_active:
        user.is_active = True
        db.flush()

    tokens = _create_session_tokens(db, user=user, settings=settings)
    db.commit()
    db.refresh(user)
    return AuthTokens(
        user=user,
        access_token=tokens.access_token,
        refresh_token=tokens.refresh_token,
        csrf_token=tokens.csrf_token,
    )
    db.refresh(user)

    access_token = create_access_token(
        user_id=user.id,
        session_id=session.id,
        settings=settings,
    )
    csrf_token = generate_csrf_token(settings.secret_key)
    return AuthTokens(
        user=user,
        access_token=access_token,
        refresh_token=raw_refresh,
        csrf_token=csrf_token,
    )


def register_user(
    db: Session,
    payload: RegisterRequest,
    settings: Settings,
) -> AuthTokens:
    """Create a new user account and open an authenticated session."""
    existing = db.scalar(select(User).where(User.email == payload.email))
    if existing is not None:
        raise EmailAlreadyExistsError()

    user = User(
        id=uuid.uuid4(),
        email=payload.email,
        password_hash=hash_password(payload.password),
        display_name=payload.display_name,
        timezone=payload.timezone,
        theme_preference="system",
        is_active=True,
    )
    db.add(user)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise EmailAlreadyExistsError() from exc

    return _create_session_tokens(db, user=user, settings=settings)


def login_user(
    db: Session,
    payload: LoginRequest,
    settings: Settings,
) -> AuthTokens:
    """Authenticate an existing active user and create a new session family."""
    user = db.scalar(select(User).where(User.email == payload.email))
    if user is None or not user.is_active:
        raise InvalidCredentialsError()

    if not verify_password(payload.password, user.password_hash):
        raise InvalidCredentialsError()

    return _create_session_tokens(db, user=user, settings=settings)


def refresh_session(
    db: Session,
    raw_refresh_token: str | None,
    settings: Settings,
) -> AuthTokens:
    """Rotate refresh token under SELECT FOR UPDATE with family reuse detection."""
    if not raw_refresh_token:
        raise InvalidRefreshTokenError("Refresh token missing.")

    token_hash = hash_refresh_token(raw_refresh_token)
    rt = db.scalar(
        select(RefreshToken)
        .where(RefreshToken.token_hash == token_hash)
        .with_for_update()
    )
    if rt is None:
        raise InvalidRefreshTokenError()

    session = db.scalar(
        select(UserSession)
        .where(UserSession.id == rt.session_id)
        .with_for_update()
    )
    if session is None:
        raise InvalidRefreshTokenError()

    now = datetime.now(UTC)

    # Reuse detection: token was already used or replaced inside this session family.
    if rt.used_at is not None or rt.replaced_by_token_id is not None:
        if session.revoked_at is None:
            session.revoked_at = now
            session.revoked_reason = "token_reuse"
            db.commit()


def demo_login_user(db: Session, settings: Settings) -> AuthTokens:
    """Sign into or create a real PostgreSQL demo user account for presentation walkthroughs."""
    demo_email = "demo@wellnest.app"
    user = db.scalar(select(User).where(User.email == demo_email))
    if user is None:
        user = User(
            id=uuid.uuid4(),
            email=demo_email,
            password_hash=hash_password(uuid.uuid4().hex + "A1"),
            display_name="Demo Explorer",
            timezone="UTC",
            theme_preference="system",
            is_active=True,
        )
        db.add(user)
        db.flush()
    elif not user.is_active:
        user.is_active = True
        db.flush()

    tokens = _create_session_tokens(db, user=user, settings=settings)
    db.commit()
    db.refresh(user)
    return AuthTokens(
        user=user,
        access_token=tokens.access_token,
        refresh_token=tokens.refresh_token,
        csrf_token=tokens.csrf_token,
    )
        raise TokenReuseDetectedError()

    if session.revoked_at is not None or session.expires_at <= now or rt.expires_at <= now:
        raise InvalidRefreshTokenError("Session expired or revoked.")

    user = db.scalar(
        select(User).where(User.id == rt.user_id, User.is_active.is_(True))
    )
    if user is None:
        raise InvalidRefreshTokenError("User account is inactive or unavailable.")

    new_raw = generate_refresh_token()
    new_rt = RefreshToken(
        id=uuid.uuid4(),
        session_id=session.id,
        user_id=session.user_id,
        token_hash=hash_refresh_token(new_raw),
        parent_token_id=rt.id,
        replaced_by_token_id=None,
        expires_at=session.expires_at,
    )
    db.add(new_rt)
    db.flush()

    rt.used_at = now
    rt.replaced_by_token_id = new_rt.id
    db.commit()


def demo_login_user(db: Session, settings: Settings) -> AuthTokens:
    """Sign into or create a real PostgreSQL demo user account for presentation walkthroughs."""
    demo_email = "demo@wellnest.app"
    user = db.scalar(select(User).where(User.email == demo_email))
    if user is None:
        user = User(
            id=uuid.uuid4(),
            email=demo_email,
            password_hash=hash_password(uuid.uuid4().hex + "A1"),
            display_name="Demo Explorer",
            timezone="UTC",
            theme_preference="system",
            is_active=True,
        )
        db.add(user)
        db.flush()
    elif not user.is_active:
        user.is_active = True
        db.flush()

    tokens = _create_session_tokens(db, user=user, settings=settings)
    db.commit()
    db.refresh(user)
    return AuthTokens(
        user=user,
        access_token=tokens.access_token,
        refresh_token=tokens.refresh_token,
        csrf_token=tokens.csrf_token,
    )
    db.refresh(user)

    access_token = create_access_token(
        user_id=user.id,
        session_id=session.id,
        settings=settings,
    )
    csrf_token = generate_csrf_token(settings.secret_key)
    return AuthTokens(
        user=user,
        access_token=access_token,
        refresh_token=new_raw,
        csrf_token=csrf_token,
    )


def logout_session(
    db: Session,
    *,
    access_token: str | None,
    raw_refresh_token: str | None,
    settings: Settings,
) -> None:
    """Revoke the caller's active session (identified by access cookie or refresh cookie)."""
    session_id: uuid.UUID | None = None

    if access_token:
        try:
            payload = decode_access_token(access_token, settings, verify_exp=False)
            session_id = uuid.UUID(str(payload["sid"]))
        except ValueError:
            session_id = None

    if session_id is None and raw_refresh_token:
        token_hash = hash_refresh_token(raw_refresh_token)
        session_id = db.scalar(
            select(RefreshToken.session_id).where(RefreshToken.token_hash == token_hash)
        )

    if session_id is not None:
        now = datetime.now(UTC)
        db.execute(
            update(UserSession)
            .where(
                UserSession.id == session_id,
                UserSession.revoked_at.is_(None),
            )
            .values(revoked_at=now, revoked_reason="logout")
        )
        db.commit()


def demo_login_user(db: Session, settings: Settings) -> AuthTokens:
    """Sign into or create a real PostgreSQL demo user account for presentation walkthroughs."""
    demo_email = "demo@wellnest.app"
    user = db.scalar(select(User).where(User.email == demo_email))
    if user is None:
        user = User(
            id=uuid.uuid4(),
            email=demo_email,
            password_hash=hash_password(uuid.uuid4().hex + "A1"),
            display_name="Demo Explorer",
            timezone="UTC",
            theme_preference="system",
            is_active=True,
        )
        db.add(user)
        db.flush()
    elif not user.is_active:
        user.is_active = True
        db.flush()

    tokens = _create_session_tokens(db, user=user, settings=settings)
    db.commit()
    db.refresh(user)
    return AuthTokens(
        user=user,
        access_token=tokens.access_token,
        refresh_token=tokens.refresh_token,
        csrf_token=tokens.csrf_token,
    )


def change_password(
    db: Session,
    *,
    user: User,
    payload: ChangePasswordRequest,
) -> None:
    """Verify current password, update hash, and revoke all active user sessions."""
    if not verify_password(payload.current_password, user.password_hash):
        raise IncorrectPasswordError("Current password is incorrect.")

    now = datetime.now(UTC)
    user.password_hash = hash_password(payload.new_password)
    db.execute(
        update(UserSession)
        .where(
            UserSession.user_id == user.id,
            UserSession.revoked_at.is_(None),
        )
        .values(revoked_at=now, revoked_reason="password_change")
    )
    db.commit()


def demo_login_user(db: Session, settings: Settings) -> AuthTokens:
    """Sign into or create a real PostgreSQL demo user account for presentation walkthroughs."""
    demo_email = "demo@wellnest.app"
    user = db.scalar(select(User).where(User.email == demo_email))
    if user is None:
        user = User(
            id=uuid.uuid4(),
            email=demo_email,
            password_hash=hash_password(uuid.uuid4().hex + "A1"),
            display_name="Demo Explorer",
            timezone="UTC",
            theme_preference="system",
            is_active=True,
        )
        db.add(user)
        db.flush()
    elif not user.is_active:
        user.is_active = True
        db.flush()

    tokens = _create_session_tokens(db, user=user, settings=settings)
    db.commit()
    db.refresh(user)
    return AuthTokens(
        user=user,
        access_token=tokens.access_token,
        refresh_token=tokens.refresh_token,
        csrf_token=tokens.csrf_token,
    )
