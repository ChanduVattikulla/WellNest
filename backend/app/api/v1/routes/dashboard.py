from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.user import User
from app.schemas.wellness import DashboardTodayResponse
from app.services import dashboard_service

try:
    from app.core.dependencies import get_current_user
except ImportError:  # pragma: no cover - wired when Phase 3 auth lands

    def get_current_user() -> User:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication dependency not wired.",
        )


router = APIRouter(
    prefix="/dashboard",
    tags=["dashboard"],
)


@router.get("/today", response_model=DashboardTodayResponse)
def get_dashboard_today(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DashboardTodayResponse:
    """Return today's aggregated dashboard data anchored to the user's timezone."""
    return dashboard_service.get_dashboard_today(db, current_user)
