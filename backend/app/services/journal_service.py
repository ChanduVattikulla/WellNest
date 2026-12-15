import uuid
from datetime import date

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.wellness import JournalEntry
from app.schemas.wellness import JournalEntryCreate, JournalEntryUpdate
from app.services.progress_service import get_user_achievements
from app.utils.time import user_now_and_today


def _escape_like(term: str) -> str:
    """Escape SQL LIKE wildcard characters in user search strings."""
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def list_journals(
    db: Session,
    user_id: uuid.UUID,
    *,
    q: str | None = None,
    tag: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[JournalEntry], int]:
    """List private journal entries for user_id with search, tag, and date filters."""
    conditions = [JournalEntry.user_id == user_id]
    if start_date is not None:
        conditions.append(JournalEntry.entry_date >= start_date)
    if end_date is not None:
        conditions.append(JournalEntry.entry_date <= end_date)
    if tag is not None and tag.strip():
        conditions.append(JournalEntry.tags.contains([tag.strip()]))
    if q is not None and q.strip():
        pattern = f"%{_escape_like(q.strip())}%"
        conditions.append(
            or_(
                JournalEntry.title.ilike(pattern, escape="\\"),
                JournalEntry.content.ilike(pattern, escape="\\"),
            )
        )

    total = db.scalar(select(func.count()).select_from(JournalEntry).where(*conditions)) or 0
    rows = list(
        db.scalars(
            select(JournalEntry)
            .where(*conditions)
            .order_by(JournalEntry.entry_date.desc(), JournalEntry.created_at.desc())
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return rows, total


def get_journal_for_user(
    db: Session,
    user_id: uuid.UUID,
    journal_id: uuid.UUID,
) -> JournalEntry | None:
    """Fetch a single private journal entry scoped strictly to user_id."""
    return db.scalar(
        select(JournalEntry).where(
            JournalEntry.id == journal_id,
            JournalEntry.user_id == user_id,
        )
    )


def create_journal(db: Session, user: User, payload: JournalEntryCreate) -> JournalEntry:
    """Create a journal entry anchored to user's current local date and timezone."""
    _, entry_date, tz_name = user_now_and_today(user.timezone)
    entry = JournalEntry(
        user_id=user.id,
        title=payload.title,
        content=payload.content,
        tags=list(payload.tags),
        entry_date=entry_date,
        timezone_at_entry=tz_name,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    get_user_achievements(db, user)
    return entry


def update_journal(
    db: Session,
    user_id: uuid.UUID,
    journal_id: uuid.UUID,
    payload: JournalEntryUpdate,
) -> JournalEntry | None:
    """Update mutable journal fields while preserving immutable entry_date and timezone."""
    entry = get_journal_for_user(db, user_id, journal_id)
    if entry is None:
        return None

    fields_set = payload.model_fields_set
    if "title" in fields_set:
        entry.title = payload.title
    if "content" in fields_set and payload.content is not None:
        entry.content = payload.content
    if "tags" in fields_set and payload.tags is not None:
        entry.tags = list(payload.tags)

    db.commit()
    db.refresh(entry)
    return entry


def delete_journal(db: Session, user_id: uuid.UUID, journal_id: uuid.UUID) -> bool:
    """Delete a journal entry if owned by user_id."""
    entry = get_journal_for_user(db, user_id, journal_id)
    if entry is None:
        return False
    db.delete(entry)
    db.commit()
    return True
