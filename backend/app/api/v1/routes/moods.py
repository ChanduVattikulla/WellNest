import uuid
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.core.features import require_feature
from app.database.session import get_db
from app.models.user import User
from app.schemas.wellness import (
    MoodEntryCreate,
    MoodEntryResponse,
    MoodEntryUpdate,
    MoodListResponse,
)
from app.services import mood_service

try:
    from app.core.dependencies import get_current_user
except ImportError:  # pragma: no cover - wired when Phase 3 auth lands

    def get_current_user() -> User:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication dependency not wired.",
        )


router = APIRouter(
    prefix="/moods",
    tags=["moods"],
    dependencies=[Depends(require_feature("mood_tracking"))],
)


@router.get("", response_model=MoodListResponse)
def list_mood_entries(
    start_date: date | None = None,
    end_date: date | None = None,
    tag: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MoodListResponse:
    """List the authenticated user's mood check-ins with optional date and tag filters."""
    rows, total = mood_service.list_moods(
        db,
        current_user.id,
        start_date=start_date,
        end_date=end_date,
        tag=tag,
        limit=limit,
        offset=offset,
    )
    return MoodListResponse(
        items=[MoodEntryResponse.model_validate(item) for item in rows],
        total=total,
    )


@router.post("", response_model=MoodEntryResponse, status_code=status.HTTP_201_CREATED)
def create_mood_entry(
    payload: MoodEntryCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MoodEntryResponse:
    """Create a 5-point neutral mood entry anchored to the user's current timezone."""
    entry = mood_service.create_mood(db, current_user, payload)
    return MoodEntryResponse.model_validate(entry)


@router.get("/{mood_id}", response_model=MoodEntryResponse)
def get_mood_entry(
    mood_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MoodEntryResponse:
    """Fetch a single mood entry owned by the authenticated user."""
    entry = mood_service.get_mood_for_user(db, current_user.id, mood_id)
    if entry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Mood entry not found.",
        )
    return MoodEntryResponse.model_validate(entry)


@router.patch("/{mood_id}", response_model=MoodEntryResponse)
def update_mood_entry(
    mood_id: uuid.UUID,
    payload: MoodEntryUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MoodEntryResponse:
    """Update a mood entry without modifying its immutable local_date or timezone."""
    entry = mood_service.update_mood(db, current_user.id, mood_id, payload)
    if entry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Mood entry not found.",
        )
    return MoodEntryResponse.model_validate(entry)


@router.delete("/{mood_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_mood_entry(
    mood_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Delete a mood entry owned by the authenticated user."""
    deleted = mood_service.delete_mood(db, current_user.id, mood_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Mood entry not found.",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
