"""Create custom habit engine tables, constraints, and continuity triggers.

Revision ID: 0003_create_habit_tables
Revises: 0002_create_auth_tables
Create Date: 2026-12-15 19:15:00

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

from app.models.habit import (
    HABIT_SCHEDULE_CONTINUITY_DROP_SQL,
    HABIT_SCHEDULE_CONTINUITY_FUNCTION_SQL,
    HABIT_SCHEDULE_CONTINUITY_TRIGGER_SQL,
)

# revision identifiers, used by Alembic.
revision: str = "0003_create_habit_tables"
down_revision: str | Sequence[str] | None = "0002_create_auth_tables"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create habits, habit_schedule_versions, habit_pause_periods, and habit_logs."""
    op.create_table(
        "habits",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("direction", sa.String(length=16), nullable=False),
        sa.Column(
            "status",
            sa.String(length=16),
            server_default=sa.text("'active'"),
            nullable=False,
        ),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=True),
        sa.Column("archived_from", sa.Date(), nullable=True),
        sa.Column("challenge_days", sa.Integer(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "direction IN ('build', 'reduce')",
            name=op.f("ck_habits_direction_valid"),
        ),
        sa.CheckConstraint(
            "status IN ('active', 'paused', 'archived')",
            name=op.f("ck_habits_status_valid"),
        ),
        sa.CheckConstraint(
            "end_date IS NULL OR end_date >= start_date",
            name=op.f("ck_habits_end_date_after_start"),
        ),
        sa.CheckConstraint(
            "archived_from IS NULL OR archived_from >= start_date",
            name=op.f("ck_habits_archived_from_after_start"),
        ),
        sa.CheckConstraint(
            "challenge_days IS NULL OR challenge_days >= 1",
            name=op.f("ck_habits_challenge_days_positive"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_habits_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_habits")),
        sa.UniqueConstraint("id", "user_id", name="uq_habits_id_user_id"),
    )
    op.create_index("ix_habits_user_status", "habits", ["user_id", "status"], unique=False)

    op.create_table(
        "habit_schedule_versions",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("habit_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("effective_from", sa.Date(), nullable=False),
        sa.Column("effective_to", sa.Date(), nullable=True),
        sa.Column("tracking_type", sa.String(length=24), nullable=False),
        sa.Column("target_value", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("unit", sa.String(length=40), nullable=True),
        sa.Column("routine_steps", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("schedule_type", sa.String(length=24), nullable=False),
        sa.Column(
            "schedule_days",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column("weekly_target_count", sa.SmallInteger(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "tracking_type IN ('binary', 'quantity', 'duration', 'frequency', 'avoidance', 'routine')",
            name=op.f("ck_habit_schedule_versions_tracking_type_valid"),
        ),
        sa.CheckConstraint(
            "schedule_type IN ('daily', 'weekdays', 'custom_weekly', 'weekly_target')",
            name=op.f("ck_habit_schedule_versions_schedule_type_valid"),
        ),
        sa.CheckConstraint(
            "effective_to IS NULL OR effective_to >= effective_from",
            name=op.f("ck_habit_schedule_versions_effective_to_after_from"),
        ),
        sa.ForeignKeyConstraint(
            ["habit_id", "user_id"],
            ["habits.id", "habits.user_id"],
            name="fk_habit_schedule_versions_habit_user",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_habit_schedule_versions")),
        sa.UniqueConstraint("id", "habit_id", "user_id", name="uq_hsv_id_habit_user"),
        sa.UniqueConstraint("habit_id", "effective_from", name="uq_hsv_habit_effective_from"),
    )
    op.create_index(
        "uq_habit_open_schedule",
        "habit_schedule_versions",
        ["habit_id"],
        unique=True,
        postgresql_where=sa.text("effective_to IS NULL"),
    )
    op.execute(
        """
        ALTER TABLE habit_schedule_versions
        ADD CONSTRAINT excl_habit_schedule_versions_no_overlap
        EXCLUDE USING gist (
            habit_id WITH =,
            daterange(effective_from, COALESCE(effective_to, 'infinity'::date), '[]') WITH &&
        );
        """
    )

    op.create_table(
        "habit_pause_periods",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("habit_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("paused_from", sa.Date(), nullable=False),
        sa.Column("paused_to", sa.Date(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "paused_to IS NULL OR paused_to >= paused_from",
            name=op.f("ck_habit_pause_periods_paused_to_after_from"),
        ),
        sa.ForeignKeyConstraint(
            ["habit_id", "user_id"],
            ["habits.id", "habits.user_id"],
            name="fk_habit_pause_periods_habit_user",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_habit_pause_periods")),
    )
    op.create_index(
        "uq_habit_open_pause",
        "habit_pause_periods",
        ["habit_id"],
        unique=True,
        postgresql_where=sa.text("paused_to IS NULL"),
    )
    op.execute(
        """
        ALTER TABLE habit_pause_periods
        ADD CONSTRAINT excl_habit_pause_periods_no_overlap
        EXCLUDE USING gist (
            habit_id WITH =,
            daterange(paused_from, COALESCE(paused_to, 'infinity'::date), '[]') WITH &&
        );
        """
    )

    op.create_table(
        "habit_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("habit_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("schedule_version_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("log_date", sa.Date(), nullable=False),
        sa.Column("completed", sa.Boolean(), nullable=False),
        sa.Column("value", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("routine_progress", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("note", sa.String(length=500), nullable=True),
        sa.Column("timezone_at_log", sa.String(length=64), nullable=False),
        sa.Column("logged_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["habit_id", "user_id"],
            ["habits.id", "habits.user_id"],
            name="fk_habit_logs_habit_user",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["schedule_version_id", "habit_id", "user_id"],
            [
                "habit_schedule_versions.id",
                "habit_schedule_versions.habit_id",
                "habit_schedule_versions.user_id",
            ],
            name="fk_habit_logs_schedule_version_habit_user",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_habit_logs")),
        sa.UniqueConstraint("habit_id", "log_date", name="uq_habit_logs_habit_date"),
    )
    op.create_index(
        "ix_habit_logs_user_log_date",
        "habit_logs",
        ["user_id", sa.text("log_date DESC")],
        unique=False,
    )

    op.execute(HABIT_SCHEDULE_CONTINUITY_FUNCTION_SQL)
    op.execute(HABIT_SCHEDULE_CONTINUITY_TRIGGER_SQL)


def downgrade() -> None:
    """Drop habit continuity triggers, tables, and indexes."""
    op.execute(HABIT_SCHEDULE_CONTINUITY_DROP_SQL)
    op.drop_index("ix_habit_logs_user_log_date", table_name="habit_logs")
    op.drop_table("habit_logs")
    op.drop_index("uq_habit_open_pause", table_name="habit_pause_periods")
    op.drop_table("habit_pause_periods")
    op.drop_index("uq_habit_open_schedule", table_name="habit_schedule_versions")
    op.drop_table("habit_schedule_versions")
    op.drop_index("ix_habits_user_status", table_name="habits")
    op.drop_table("habits")
