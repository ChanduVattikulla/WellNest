import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any

import sqlalchemy as sa
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import ExcludeConstraint, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base

if TYPE_CHECKING:
    from app.models.user import User

HABIT_SCHEDULE_CONTINUITY_FUNCTION_SQL = """
CREATE OR REPLACE FUNCTION verify_habit_schedule_continuity()
RETURNS TRIGGER AS $$
DECLARE
    target_habit_id UUID;
    habit_start_date DATE;
    rec RECORD;
    version_count INTEGER := 0;
    prev_effective_to DATE := NULL;
    last_effective_to DATE := NULL;
BEGIN
    IF TG_TABLE_NAME = 'habits' THEN
        target_habit_id := COALESCE(NEW.id, OLD.id);
    ELSE
        target_habit_id := COALESCE(NEW.habit_id, OLD.habit_id);
    END IF;

    SELECT start_date
    INTO habit_start_date
    FROM habits
    WHERE id = target_habit_id;

    -- Parent habit deleted (e.g. cascade delete): exit cleanly.
    IF NOT FOUND THEN
        RETURN NULL;
    END IF;

    FOR rec IN
        SELECT effective_from, effective_to
        FROM habit_schedule_versions
        WHERE habit_id = target_habit_id
        ORDER BY effective_from ASC
    LOOP
        version_count := version_count + 1;

        IF version_count = 1 THEN
            IF rec.effective_from <> habit_start_date THEN
                RAISE EXCEPTION
                    'Habit % initial schedule effective_from (%) must equal habits.start_date (%)',
                    target_habit_id, rec.effective_from, habit_start_date;
            END IF;
        ELSE
            IF prev_effective_to IS NULL OR rec.effective_from <> prev_effective_to + 1 THEN
                RAISE EXCEPTION
                    'Habit % schedule versions must be contiguous without gaps (prev effective_to %, next effective_from %)',
                    target_habit_id, prev_effective_to, rec.effective_from;
            END IF;
        END IF;

        prev_effective_to := rec.effective_to;
        last_effective_to := rec.effective_to;
    END LOOP;

    IF version_count = 0 THEN
        RAISE EXCEPTION 'Habit % must have at least one schedule version', target_habit_id;
    END IF;

    IF last_effective_to IS NOT NULL THEN
        RAISE EXCEPTION
            'Habit % final schedule version must be open-ended (effective_to IS NULL)',
            target_habit_id;
    END IF;

    RETURN NULL;
END;
$$ LANGUAGE plpgsql;
"""

HABIT_SCHEDULE_CONTINUITY_TRIGGER_SQL = """
DROP TRIGGER IF EXISTS trg_habit_schedule_continuity ON habit_schedule_versions;
CREATE CONSTRAINT TRIGGER trg_habit_schedule_continuity
AFTER INSERT OR UPDATE OR DELETE ON habit_schedule_versions
DEFERRABLE INITIALLY DEFERRED
FOR EACH ROW
EXECUTE FUNCTION verify_habit_schedule_continuity();

DROP TRIGGER IF EXISTS trg_habits_schedule_continuity ON habits;
CREATE CONSTRAINT TRIGGER trg_habits_schedule_continuity
AFTER INSERT OR UPDATE OF start_date ON habits
DEFERRABLE INITIALLY DEFERRED
FOR EACH ROW
EXECUTE FUNCTION verify_habit_schedule_continuity();
"""

HABIT_SCHEDULE_CONTINUITY_DROP_SQL = """
DROP TRIGGER IF EXISTS trg_habits_schedule_continuity ON habits;
DROP TRIGGER IF EXISTS trg_habit_schedule_continuity ON habit_schedule_versions;
DROP FUNCTION IF EXISTS verify_habit_schedule_continuity();
"""


class Habit(Base):
    """User-owned custom habit definition and lifecycle metadata."""

    __tablename__ = "habits"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    direction: Mapped[str] = mapped_column(String(16), nullable=False)
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, server_default=sa.text("'active'")
    )
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    archived_from: Mapped[date | None] = mapped_column(Date, nullable=True)
    challenge_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    user: Mapped["User"] = relationship("User", passive_deletes=True)
    schedule_versions: Mapped[list["HabitScheduleVersion"]] = relationship(
        back_populates="habit",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="HabitScheduleVersion.effective_from.asc()",
        overlaps="habit",
    )
    pause_periods: Mapped[list["HabitPausePeriod"]] = relationship(
        back_populates="habit",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="HabitPausePeriod.paused_from.asc()",
        overlaps="habit",
    )
    logs: Mapped[list["HabitLog"]] = relationship(
        back_populates="habit",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="HabitLog.log_date.asc()",
        overlaps="habit",
    )

    __table_args__ = (
        UniqueConstraint("id", "user_id", name="uq_habits_id_user_id"),
        CheckConstraint("direction IN ('build', 'reduce')", name="direction_valid"),
        CheckConstraint("status IN ('active', 'paused', 'archived')", name="status_valid"),
        CheckConstraint("end_date IS NULL OR end_date >= start_date", name="end_date_after_start"),
        CheckConstraint(
            "archived_from IS NULL OR archived_from >= start_date",
            name="archived_from_after_start",
        ),
        CheckConstraint(
            "challenge_days IS NULL OR challenge_days >= 1",
            name="challenge_days_positive",
        ),
        Index("ix_habits_user_status", "user_id", "status"),
    )


class HabitScheduleVersion(Base):
    """Non-overlapping, gap-free schedule and tracking rule version for a habit."""

    __tablename__ = "habit_schedule_versions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    habit_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    tracking_type: Mapped[str] = mapped_column(String(24), nullable=False)
    target_value: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    unit: Mapped[str | None] = mapped_column(String(40), nullable=True)
    routine_steps: Mapped[list[dict[str, Any]] | None] = mapped_column(JSONB, nullable=True)
    schedule_type: Mapped[str] = mapped_column(String(24), nullable=False)
    schedule_days: Mapped[list[int]] = mapped_column(
        JSONB, nullable=False, server_default=sa.text("'[]'::jsonb")
    )
    weekly_target_count: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    habit: Mapped[Habit] = relationship(
        back_populates="schedule_versions",
        foreign_keys=[habit_id, user_id],
        overlaps="schedule_versions",
    )

    __table_args__ = (
        ForeignKeyConstraint(
            ["habit_id", "user_id"],
            ["habits.id", "habits.user_id"],
            ondelete="CASCADE",
            name="fk_habit_schedule_versions_habit_user",
        ),
        UniqueConstraint("id", "habit_id", "user_id", name="uq_hsv_id_habit_user"),
        UniqueConstraint("habit_id", "effective_from", name="uq_hsv_habit_effective_from"),
        CheckConstraint(
            "tracking_type IN ('binary', 'quantity', 'duration', 'frequency', 'avoidance', 'routine')",
            name="tracking_type_valid",
        ),
        CheckConstraint(
            "schedule_type IN ('daily', 'weekdays', 'custom_weekly', 'weekly_target')",
            name="schedule_type_valid",
        ),
        CheckConstraint(
            "effective_to IS NULL OR effective_to >= effective_from",
            name="effective_to_after_from",
        ),
        Index(
            "uq_habit_open_schedule",
            "habit_id",
            unique=True,
            postgresql_where=sa.text("effective_to IS NULL"),
        ),
        ExcludeConstraint(
            (sa.column("habit_id"), "="),
            (
                sa.text("daterange(effective_from, COALESCE(effective_to, 'infinity'::date), '[]')"),
                "&&",
            ),
            name="excl_habit_schedule_versions_no_overlap",
            using="gist",
        ),
    )


class HabitPausePeriod(Base):
    """Non-overlapping calendar pause interval for a habit."""

    __tablename__ = "habit_pause_periods"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    habit_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    paused_from: Mapped[date] = mapped_column(Date, nullable=False)
    paused_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    habit: Mapped[Habit] = relationship(
        back_populates="pause_periods",
        foreign_keys=[habit_id, user_id],
        overlaps="pause_periods",
    )

    __table_args__ = (
        ForeignKeyConstraint(
            ["habit_id", "user_id"],
            ["habits.id", "habits.user_id"],
            ondelete="CASCADE",
            name="fk_habit_pause_periods_habit_user",
        ),
        CheckConstraint(
            "paused_to IS NULL OR paused_to >= paused_from",
            name="paused_to_after_from",
        ),
        Index(
            "uq_habit_open_pause",
            "habit_id",
            unique=True,
            postgresql_where=sa.text("paused_to IS NULL"),
        ),
        ExcludeConstraint(
            (sa.column("habit_id"), "="),
            (
                sa.text("daterange(paused_from, COALESCE(paused_to, 'infinity'::date), '[]')"),
                "&&",
            ),
            name="excl_habit_pause_periods_no_overlap",
            using="gist",
        ),
    )


class HabitLog(Base):
    """Daily habit log bound to a specific habit, owner, and schedule version."""

    __tablename__ = "habit_logs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    habit_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    schedule_version_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    log_date: Mapped[date] = mapped_column(Date, nullable=False)
    completed: Mapped[bool] = mapped_column(Boolean, nullable=False)
    value: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    routine_progress: Mapped[dict[str, bool] | None] = mapped_column(JSONB, nullable=True)
    note: Mapped[str | None] = mapped_column(String(500), nullable=True)
    timezone_at_log: Mapped[str] = mapped_column(String(64), nullable=False)
    logged_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    habit: Mapped[Habit] = relationship(
        back_populates="logs",
        foreign_keys=[habit_id, user_id],
        overlaps="logs",
    )
    schedule_version: Mapped[HabitScheduleVersion] = relationship(
        foreign_keys=[schedule_version_id, habit_id, user_id],
        overlaps="habit,logs",
    )

    __table_args__ = (
        ForeignKeyConstraint(
            ["habit_id", "user_id"],
            ["habits.id", "habits.user_id"],
            ondelete="CASCADE",
            name="fk_habit_logs_habit_user",
        ),
        ForeignKeyConstraint(
            ["schedule_version_id", "habit_id", "user_id"],
            [
                "habit_schedule_versions.id",
                "habit_schedule_versions.habit_id",
                "habit_schedule_versions.user_id",
            ],
            name="fk_habit_logs_schedule_version_habit_user",
        ),
        UniqueConstraint("habit_id", "log_date", name="uq_habit_logs_habit_date"),
        Index("ix_habit_logs_user_log_date", "user_id", sa.text("log_date DESC")),
    )
