from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.features import require_feature
from app.database.session import get_db
from app.models.user import User
from app.schemas.wellness import (
    AchievementsResponse,
    HeatmapResponse,
    MoodTimelineResponse,
    ProgressHabitsResponse,
    ProgressSummaryResponse,
)
from app.services import progress_service

try:
    from app.core.dependencies import get_current_user
except ImportError:  # pragma: no cover - wired when Phase 3 auth lands

    def get_current_user() -> User:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication dependency not wired.",
        )


router = APIRouter(
    prefix="/progress",
    tags=["progress"],
    dependencies=[Depends(require_feature("basic_analytics"))],
)


@router.get("/summary", response_model=ProgressSummaryResponse)
def get_progress_summary(
    range: Literal["week", "month"] = Query(default="week"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProgressSummaryResponse:
    """Return real-data weekly or monthly progress metrics for the current user."""
    return progress_service.get_progress_summary(db, current_user, range_type=range)


@router.get("/mood-timeline", response_model=MoodTimelineResponse)
def get_mood_timeline(
    days: int = Query(default=30, ge=7, le=365),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MoodTimelineResponse:
    """Return daily mood timeline points and distribution from stored mood entries."""
    return progress_service.get_mood_timeline(db, current_user, days=days)


@router.get("/heatmap", response_model=HeatmapResponse)
def get_activity_heatmap(
    days: int = Query(default=90, ge=7, le=365),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> HeatmapResponse:
    """Return multi-day activity heatmap including historical habit completions."""
    return progress_service.get_activity_heatmap(db, current_user, days=days)


@router.get("/habits", response_model=ProgressHabitsResponse)
def get_habits_progress(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProgressHabitsResponse:
    """Return completion rates and streaks across all user habits."""
    return progress_service.get_habits_progress(db, current_user)


@router.get("/achievements", response_model=AchievementsResponse)
def get_achievements(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AchievementsResponse:
    """Return non-judgmental V1 participation milestones evaluated from real data."""
    return progress_service.get_user_achievements(db, current_user)
