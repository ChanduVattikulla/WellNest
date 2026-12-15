import uuid
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.wellness import MoodEntry
from app.schemas.wellness import MOOD_LABELS, MoodEntryCreate, MoodEntryUpdate
from app.services.progress_service import get_user_achievements
from app.utils.time import user_now_and_today


def list_moods(
    db: Session,
    user_id: uuid.UUID,
    *,
    start_date: date | None = None,
    end_date: date | None = None,
    tag: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[MoodEntry], int]:
    """List mood entries strictly owned by user_id with optional date and tag filters."""
    conditions = [MoodEntry.user_id == user_id]
    if start_date is not None:
        conditions.append(MoodEntry.local_date >= start_date)
    if end_date is not None:
        conditions.append(MoodEntry.local_date <= end_date)
    if tag is not None and tag.strip():
        conditions.append(MoodEntry.tags.contains([tag.strip()]))

    total = db.scalar(select(func.count()).select_from(MoodEntry).where(*conditions)) or 0
    rows = list(
        db.scalars(
            select(MoodEntry)
            .where(*conditions)
            .order_by(
                MoodEntry.local_date.desc(),
                MoodEntry.recorded_at.desc(),
                MoodEntry.created_at.desc(),
            )
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return rows, total


def get_mood_for_user(
    db: Session,
    user_id: uuid.UUID,
    mood_id: uuid.UUID,
) -> MoodEntry | None:
    """Fetch a single mood entry scoped strictly to user_id."""
    return db.scalar(
        select(MoodEntry).where(
            MoodEntry.id == mood_id,
            MoodEntry.user_id == user_id,
        )
    )


def create_mood(db: Session, user: User, payload: MoodEntryCreate) -> MoodEntry:
    """Create a mood entry anchored to the user's current local date and timezone."""
    utc_now, local_date, tz_name = user_now_and_today(user.timezone)
    label = payload.mood_label or MOOD_LABELS[payload.mood_level]
    entry = MoodEntry(
        user_id=user.id,
        mood_level=payload.mood_level,
        mood_label=label,
        tags=list(payload.tags),
        note=payload.note,
        recorded_at=utc_now,
        local_date=local_date,
        timezone_at_entry=tz_name,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    get_user_achievements(db, user)
    return entry


def update_mood(
    db: Session,
    user_id: uuid.UUID,
    mood_id: uuid.UUID,
    payload: MoodEntryUpdate,
) -> MoodEntry | None:
    """Update mutable mood fields while preserving immutable local_date and timezone_at_entry."""
    entry = get_mood_for_user(db, user_id, mood_id)
    if entry is None:
        return None

    fields_set = payload.model_fields_set
    if "mood_level" in fields_set and payload.mood_level is not None:
        entry.mood_level = payload.mood_level
        if "mood_label" not in fields_set or payload.mood_label is None:
            entry.mood_label = MOOD_LABELS[payload.mood_level]
    if "mood_label" in fields_set and payload.mood_label is not None:
        entry.mood_label = payload.mood_label
    if "tags" in fields_set and payload.tags is not None:
        entry.tags = list(payload.tags)
    if "note" in fields_set:
        entry.note = payload.note

    db.commit()
    db.refresh(entry)
    return entry


def delete_mood(db: Session, user_id: uuid.UUID, mood_id: uuid.UUID) -> bool:
    """Delete a mood entry if owned by user_id."""
    entry = get_mood_for_user(db, user_id, mood_id)
    if entry is None:
        return False
    db.delete(entry)
    db.commit()
    return True
