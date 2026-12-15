import uuid
from datetime import date

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.core.features import require_feature
from app.database.session import get_db
from app.models.user import User
from app.schemas.habit import (
    HabitCreateRequest,
    HabitDetailRead,
    HabitListResponse,
    HabitLogUpsertRequest,
    HabitLogUpsertResponse,
    HabitRead,
    HabitStatus,
    HabitUpdateRequest,
)
from app.services import habit_service

router = APIRouter(
    prefix="/habits",
    tags=["habits"],
    dependencies=[Depends(require_feature("habit_engine"))],
)


@router.get("", response_model=HabitListResponse)
def list_user_habits(
    status_filter: HabitStatus | None = Query(default=None, alias="status"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> HabitListResponse:
    """List habits owned by the authenticated user with streak and today metrics."""
    return habit_service.list_habits(db, user=current_user, status_filter=status_filter)


@router.post("", response_model=HabitRead, status_code=status.HTTP_201_CREATED)
def create_user_habit(
    payload: HabitCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> HabitRead:
    """Create a custom habit and its initial schedule version."""
    return habit_service.create_habit(db, user=current_user, payload=payload)


@router.get("/{habit_id}", response_model=HabitDetailRead)
def get_user_habit(
    habit_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> HabitDetailRead:
    """Return full habit details, schedule versions, pause periods, and logs."""
    return habit_service.get_habit_detail(db, user=current_user, habit_id=habit_id)


@router.patch("/{habit_id}", response_model=HabitRead)
def update_user_habit(
    habit_id: uuid.UUID,
    payload: HabitUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> HabitRead:
    """Update habit metadata or append a non-retroactive schedule version."""
    return habit_service.update_habit(
        db, user=current_user, habit_id=habit_id, payload=payload
    )


@router.delete("/{habit_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user_habit(
    habit_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Delete a habit owned by the authenticated user."""
    habit_service.delete_habit(db, user=current_user, habit_id=habit_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{habit_id}/pause", response_model=HabitRead)
def pause_user_habit(
    habit_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> HabitRead:
    """Pause an active habit (starting tomorrow if today already has a log)."""
    return habit_service.pause_habit(db, user=current_user, habit_id=habit_id)


@router.post("/{habit_id}/resume", response_model=HabitRead)
def resume_user_habit(
    habit_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> HabitRead:
    """Resume a paused habit."""
    return habit_service.resume_habit(db, user=current_user, habit_id=habit_id)


@router.post("/{habit_id}/archive", response_model=HabitRead)
def archive_user_habit(
    habit_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> HabitRead:
    """Archive a habit while preserving historical logs and today's completed log."""
    return habit_service.archive_habit(db, user=current_user, habit_id=habit_id)


@router.put("/{habit_id}/logs/{log_date}", response_model=HabitLogUpsertResponse)
def upsert_user_habit_log(
    habit_id: uuid.UUID,
    log_date: date,
    payload: HabitLogUpsertRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> HabitLogUpsertResponse:
    """Create or update a dated log entry for a user-owned habit."""
    return habit_service.upsert_habit_log(
        db,
        user=current_user,
        habit_id=habit_id,
        log_date=log_date,
        payload=payload,
    )


@router.delete("/{habit_id}/logs/{log_date}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user_habit_log(
    habit_id: uuid.UUID,
    log_date: date,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Delete a dated log entry for a user-owned habit."""
    habit_service.delete_habit_log(
        db, user=current_user, habit_id=habit_id, log_date=log_date
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
