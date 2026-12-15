from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.dependencies import get_current_user
from app.core.features import require_feature
from app.core.security import clear_auth_cookies
from app.database.session import get_db
from app.models.user import User
from app.schemas.auth import MessageResponse
from app.schemas.user import (
    UserDeleteRequest,
    UserExportResponse,
    UserResponse,
    UserUpdateRequest,
)
from app.services.auth_service import AuthServiceError
from app.services.user_service import (
    delete_user_account,
    export_user_data,
    update_user_profile,
)

router = APIRouter(
    prefix="/users",
    tags=["users"],
    dependencies=[Depends(require_feature("auth_accounts"))],
)


@router.patch("/me", response_model=UserResponse)
def patch_me(
    payload: UserUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserResponse:
    """Update display_name, IANA timezone, or theme_preference for current user."""
    updated = update_user_profile(db, user=current_user, payload=payload)
    return UserResponse.model_validate(updated)


@router.get("/me/export", response_model=UserExportResponse)
def export_me(
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserExportResponse:
    """Return a single-archive JSON export of all records owned by current user."""
    response.headers["Content-Disposition"] = 'attachment; filename="wellnest-export.json"'
    response.headers["Cache-Control"] = "no-store"
    return export_user_data(db, user=current_user)


@router.delete("/me", response_model=MessageResponse)
def delete_me(
    payload: UserDeleteRequest,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> MessageResponse:
    """Permanently delete the authenticated user's account and clear cookies."""
    try:
        delete_user_account(db, user=current_user, payload=payload)
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc

    clear_auth_cookies(response, settings)
    response.headers["Cache-Control"] = "no-store"
    return MessageResponse(detail="Account permanently deleted.")
