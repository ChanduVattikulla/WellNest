import uuid
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any

import sqlalchemy as sa
from sqlalchemy.orm import Session

from app.core.security import verify_password
from app.models.user import User
from app.schemas.user import (
    UserDeleteRequest,
    UserExportResponse,
    UserExportUserSchema,
    UserUpdateRequest,
)
from app.services.auth_service import IncorrectPasswordError


def _serialize_value(val: Any) -> Any:
    if isinstance(val, uuid.UUID):
        return str(val)
    if isinstance(val, datetime | date):
        return val.isoformat()
    if isinstance(val, Decimal):
        return float(val)
    if isinstance(val, list):
        return [_serialize_value(item) for item in val]
    if isinstance(val, dict):
        return {k: _serialize_value(v) for k, v in val.items()}
    return val


def _query_user_rows(
    db: Session,
    *,
    existing_tables: set[str],
    table_name: str,
    user_id: uuid.UUID,
    order_clause: str,
) -> list[dict[str, Any]]:
    if table_name not in existing_tables:
        return []
    rows = db.execute(
        sa.text(f"SELECT * FROM {table_name} WHERE user_id = :user_id ORDER BY {order_clause}"),
        {"user_id": user_id},
    ).mappings()
    return [{k: _serialize_value(v) for k, v in dict(row).items()} for row in rows]


def update_user_profile(
    db: Session,
    *,
    user: User,
    payload: UserUpdateRequest,
) -> User:
    """Update allowed user profile preferences."""
    if "display_name" in payload.model_fields_set and payload.display_name is not None:
        user.display_name = payload.display_name
    if "timezone" in payload.model_fields_set and payload.timezone is not None:
        user.timezone = payload.timezone
    if (
        "theme_preference" in payload.model_fields_set
        and payload.theme_preference is not None
    ):
        user.theme_preference = payload.theme_preference

    db.commit()
    db.refresh(user)
    return user


def export_user_data(db: Session, *, user: User) -> UserExportResponse:
    """Assemble a JSON archive of the user's profile and available wellness records."""
    existing_tables = set(sa.inspect(db.get_bind()).get_table_names())

    mood_entries = _query_user_rows(
        db,
        existing_tables=existing_tables,
        table_name="mood_entries",
        user_id=user.id,
        order_clause="recorded_at DESC",
    )
    journal_entries = _query_user_rows(
        db,
        existing_tables=existing_tables,
        table_name="journal_entries",
        user_id=user.id,
        order_clause="entry_date DESC, created_at DESC",
    )

    habits = _query_user_rows(
        db,
        existing_tables=existing_tables,
        table_name="habits",
        user_id=user.id,
        order_clause="created_at ASC",
    )
    if habits:
        schedule_versions = _query_user_rows(
            db,
            existing_tables=existing_tables,
            table_name="habit_schedule_versions",
            user_id=user.id,
            order_clause="effective_from ASC",
        )
        pause_periods = _query_user_rows(
            db,
            existing_tables=existing_tables,
            table_name="habit_pause_periods",
            user_id=user.id,
            order_clause="paused_from ASC",
        )
        habit_logs = _query_user_rows(
            db,
            existing_tables=existing_tables,
            table_name="habit_logs",
            user_id=user.id,
            order_clause="log_date DESC",
        )
        versions_by_habit: dict[str, list[dict[str, Any]]] = {}
        pauses_by_habit: dict[str, list[dict[str, Any]]] = {}
        logs_by_habit: dict[str, list[dict[str, Any]]] = {}
        for row in schedule_versions:
            versions_by_habit.setdefault(row["habit_id"], []).append(row)
        for row in pause_periods:
            pauses_by_habit.setdefault(row["habit_id"], []).append(row)
        for row in habit_logs:
            logs_by_habit.setdefault(row["habit_id"], []).append(row)
        for habit in habits:
            hid = habit["id"]
            habit["schedule_versions"] = versions_by_habit.get(hid, [])
            habit["pause_periods"] = pauses_by_habit.get(hid, [])
            habit["logs"] = logs_by_habit.get(hid, [])

    exercise_logs = _query_user_rows(
        db,
        existing_tables=existing_tables,
        table_name="exercise_logs",
        user_id=user.id,
        order_clause="completed_at DESC",
    )
    achievements = _query_user_rows(
        db,
        existing_tables=existing_tables,
        table_name="user_achievements",
        user_id=user.id,
        order_clause="unlocked_at DESC",
    )

    return UserExportResponse(
        exported_at=datetime.now(UTC),
        user=UserExportUserSchema.model_validate(user),
        mood_entries=mood_entries,
        journal_entries=journal_entries,
        habits=habits,
        exercise_logs=exercise_logs,
        achievements=achievements,
    )


def delete_user_account(
    db: Session,
    *,
    user: User,
    payload: UserDeleteRequest,
) -> None:
    """Verify password and permanently cascade-delete the user account."""
    if not verify_password(payload.password, user.password_hash):
        raise IncorrectPasswordError("Password is incorrect.")

    db.execute(sa.delete(User).where(User.id == user.id))
    db.commit()
