import uuid
from datetime import date

from fastapi import APIRouter, Body, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.features import require_feature
from app.database.session import get_db
from app.models.user import User
from app.schemas.wellness import (
    ExerciseListResponse,
    ExerciseLogCreate,
    ExerciseLogListResponse,
    ExerciseLogResponse,
    ExerciseResponse,
)
from app.services import exercise_service

try:
    from app.core.dependencies import get_current_user
except ImportError:  # pragma: no cover - wired when Phase 3 auth lands

    def get_current_user() -> User:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication dependency not wired.",
        )


router = APIRouter(
    prefix="/exercises",
    tags=["exercises"],
    dependencies=[Depends(require_feature("guided_exercises"))],
)


@router.get("", response_model=ExerciseListResponse)
def list_exercises(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ExerciseListResponse:
    """List active non-medical guided breathing, grounding, and relaxation exercises."""
    _ = current_user
    rows = exercise_service.list_active_exercises(db)
    return ExerciseListResponse(
        items=[ExerciseResponse.model_validate(item) for item in rows]
    )


@router.get("/logs", response_model=ExerciseLogListResponse)
def list_exercise_logs(
    start_date: date | None = None,
    end_date: date | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ExerciseLogListResponse:
    """List the authenticated user's completed wellness exercise sessions."""
    rows, total = exercise_service.list_exercise_logs(
        db,
        current_user.id,
        start_date=start_date,
        end_date=end_date,
        limit=limit,
        offset=offset,
    )
    return ExerciseLogListResponse(
        items=[exercise_service.serialize_exercise_log(row) for row in rows],
        total=total,
    )


@router.post(
    "/{exercise_id}/logs",
    response_model=ExerciseLogResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_exercise_log(
    exercise_id: uuid.UUID,
    payload: ExerciseLogCreate | None = Body(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ExerciseLogResponse:
    """Log completion of a guided wellness exercise session."""
    log = exercise_service.log_exercise_completion(db, current_user, exercise_id, payload)
    if log is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Exercise not found.",
        )
    return exercise_service.serialize_exercise_log(log)
