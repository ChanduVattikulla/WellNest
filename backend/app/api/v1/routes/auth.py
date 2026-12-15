from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.csrf import generate_csrf_token, verify_csrf_token
from app.core.dependencies import get_current_user
from app.core.features import require_feature
from app.core.security import (
    ACCESS_COOKIE_NAME,
    CSRF_COOKIE_NAME,
    REFRESH_COOKIE_NAME,
    clear_auth_cookies,
    set_auth_cookies,
    set_csrf_cookie,
)
from app.database.session import get_db
from app.models.user import User
from app.schemas.auth import (
    AuthResponse,
    ChangePasswordRequest,
    CsrfResponse,
    LoginRequest,
    MessageResponse,
    RegisterRequest,
)
from app.schemas.user import UserResponse
from app.services.auth_service import (
    AuthServiceError,
    change_password,
    demo_login_user,
    login_user,
    logout_session,
    refresh_session,
    register_user,
)

router = APIRouter(
    prefix="/auth",
    tags=["auth"],
    dependencies=[Depends(require_feature("auth_accounts"))],
)


@router.get("/csrf", response_model=CsrfResponse)
def get_csrf_token(
    request: Request,
    response: Response,
    settings: Settings = Depends(get_settings),
) -> CsrfResponse:
    """Initialize or return the signed double-submit CSRF cookie token."""
    existing = request.cookies.get(CSRF_COOKIE_NAME, "")
    if existing and verify_csrf_token(existing, settings.secret_key):
        token = existing
    else:
        token = generate_csrf_token(settings.secret_key)
        set_csrf_cookie(response, csrf_token=token, settings=settings)
    response.headers["Cache-Control"] = "no-store"
    return CsrfResponse(csrf_token=token)


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AuthResponse:
    """Register a new user account and set session cookies."""
    try:
        tokens = register_user(db, payload, settings)
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc

    set_auth_cookies(
        response,
        access_token=tokens.access_token,
        refresh_token=tokens.refresh_token,
        csrf_token=tokens.csrf_token,
        settings=settings,
    )
    response.headers["Cache-Control"] = "no-store"
    return AuthResponse(user=UserResponse.model_validate(tokens.user))


@router.post("/login", response_model=AuthResponse)
def login(
    payload: LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AuthResponse:
    """Authenticate user credentials and set session cookies."""
    try:
        tokens = login_user(db, payload, settings)
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc

    set_auth_cookies(
        response,
        access_token=tokens.access_token,
        refresh_token=tokens.refresh_token,
        csrf_token=tokens.csrf_token,
        settings=settings,
    )
    response.headers["Cache-Control"] = "no-store"
    return AuthResponse(user=UserResponse.model_validate(tokens.user))


@router.post("/refresh", response_model=AuthResponse)
def refresh(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AuthResponse | JSONResponse:
    """Rotate refresh token and detect token reuse across the session family."""
    raw_refresh = request.cookies.get(REFRESH_COOKIE_NAME)
    try:
        tokens = refresh_session(db, raw_refresh, settings)
    except AuthServiceError as exc:
        if exc.clear_cookies:
            error_response = JSONResponse(
                status_code=exc.status_code,
                content={"detail": exc.detail},
                headers={"Cache-Control": "no-store"},
            )
            clear_auth_cookies(error_response, settings)
            return error_response
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc

    set_auth_cookies(
        response,
        access_token=tokens.access_token,
        refresh_token=tokens.refresh_token,
        csrf_token=tokens.csrf_token,
        settings=settings,
    )
    response.headers["Cache-Control"] = "no-store"
    return AuthResponse(user=UserResponse.model_validate(tokens.user))


@router.post("/logout", response_model=MessageResponse)
def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> MessageResponse:
    """Revoke the active session and clear authentication cookies."""
    logout_session(
        db,
        access_token=request.cookies.get(ACCESS_COOKIE_NAME),
        raw_refresh_token=request.cookies.get(REFRESH_COOKIE_NAME),
        settings=settings,
    )
    clear_auth_cookies(response, settings)
    response.headers["Cache-Control"] = "no-store"
    return MessageResponse(detail="Logged out.")


@router.post("/change-password", response_model=MessageResponse)
def update_password(
    payload: ChangePasswordRequest,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> MessageResponse:
    """Change the authenticated user's password and revoke all active sessions."""
    try:
        change_password(db, user=current_user, payload=payload)
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc

    clear_auth_cookies(response, settings)
    response.headers["Cache-Control"] = "no-store"
    return MessageResponse(detail="Password updated. Please sign in again.")


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)) -> UserResponse:
    """Return the authenticated user's profile."""
    return UserResponse.model_validate(current_user)


@router.post("/demo", response_model=AuthResponse)
def demo_login(
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AuthResponse:
    """One-click demo account login backed by a real PostgreSQL user session."""
    if not settings.allow_demo_login:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Demo login is disabled.",
        )
    tokens = demo_login_user(db, settings)
    set_auth_cookies(
        response,
        access_token=tokens.access_token,
        refresh_token=tokens.refresh_token,
        csrf_token=tokens.csrf_token,
        settings=settings,
    )
    response.headers["Cache-Control"] = "no-store"
    return AuthResponse(user=UserResponse.model_validate(tokens.user))
