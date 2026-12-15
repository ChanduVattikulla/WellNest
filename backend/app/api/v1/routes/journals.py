import uuid
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.core.features import require_feature
from app.database.session import get_db
from app.models.user import User
from app.schemas.wellness import (
    JournalEntryCreate,
    JournalEntryResponse,
    JournalEntryUpdate,
    JournalListResponse,
)
from app.services import journal_service

try:
    from app.core.dependencies import get_current_user
except ImportError:  # pragma: no cover - wired when Phase 3 auth lands

    def get_current_user() -> User:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication dependency not wired.",
        )


router = APIRouter(
    prefix="/journals",
    tags=["journals"],
    dependencies=[Depends(require_feature("journal"))],
)


@router.get("", response_model=JournalListResponse)
def list_journal_entries(
    q: str | None = None,
    tag: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JournalListResponse:
    """List the authenticated user's private journal entries with search and filters."""
    rows, total = journal_service.list_journals(
        db,
        current_user.id,
        q=q,
        tag=tag,
        start_date=start_date,
        end_date=end_date,
        limit=limit,
        offset=offset,
    )
    return JournalListResponse(
        items=[JournalEntryResponse.model_validate(item) for item in rows],
        total=total,
    )


@router.post("", response_model=JournalEntryResponse, status_code=status.HTTP_201_CREATED)
def create_journal_entry(
    payload: JournalEntryCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JournalEntryResponse:
    """Create a private journal entry anchored to the user's current local date."""
    entry = journal_service.create_journal(db, current_user, payload)
    return JournalEntryResponse.model_validate(entry)


@router.get("/{journal_id}", response_model=JournalEntryResponse)
def get_journal_entry(
    journal_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JournalEntryResponse:
    """Fetch a single private journal entry owned by the authenticated user."""
    entry = journal_service.get_journal_for_user(db, current_user.id, journal_id)
    if entry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Journal entry not found.",
        )
    return JournalEntryResponse.model_validate(entry)


@router.patch("/{journal_id}", response_model=JournalEntryResponse)
def update_journal_entry(
    journal_id: uuid.UUID,
    payload: JournalEntryUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JournalEntryResponse:
    """Update a journal entry without modifying immutable entry_date or timezone."""
    entry = journal_service.update_journal(db, current_user.id, journal_id, payload)
    if entry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Journal entry not found.",
        )
    return JournalEntryResponse.model_validate(entry)


@router.delete("/{journal_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_journal_entry(
    journal_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Delete a private journal entry owned by the authenticated user."""
    deleted = journal_service.delete_journal(db, current_user.id, journal_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Journal entry not found.",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
