"""Create wellness, toolkit, and achievement tables and seed V1 catalog.

Revision ID: 0004_create_wellness_tables
Revises: 0002_create_auth_tables
Create Date: 2026-12-15 18:40:00

"""
import json
import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

from app.services.exercise_service import EXERCISE_SEED_DATA
from app.services.progress_service import ACHIEVEMENT_SEED_DATA

# revision identifiers, used by Alembic.
revision: str = "0004_create_wellness_tables"
down_revision: str | Sequence[str] | None = "0003_create_habit_tables"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create mood_entries, journal_entries, exercises, exercise_logs, achievements, user_achievements."""
    op.create_table(
        "mood_entries",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("mood_level", sa.SmallInteger(), nullable=False),
        sa.Column("mood_label", sa.String(length=32), nullable=False),
        sa.Column(
            "tags",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column(
            "recorded_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("local_date", sa.Date(), nullable=False),
        sa.Column("timezone_at_entry", sa.String(length=64), nullable=False),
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
            "mood_level BETWEEN 1 AND 5",
            name=op.f("ck_mood_entries_mood_level_range"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_mood_entries_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_mood_entries")),
    )
    op.create_index(
        "ix_mood_entries_user_local_date",
        "mood_entries",
        ["user_id", sa.text("local_date DESC")],
        unique=False,
    )
    op.create_index(
        "ix_mood_entries_user_recorded_at",
        "mood_entries",
        ["user_id", sa.text("recorded_at DESC")],
        unique=False,
    )

    op.create_table(
        "journal_entries",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=True),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column(
            "tags",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column("entry_date", sa.Date(), nullable=False),
        sa.Column("timezone_at_entry", sa.String(length=64), nullable=False),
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
            ["user_id"],
            ["users.id"],
            name=op.f("fk_journal_entries_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_journal_entries")),
    )
    op.create_index(
        "ix_journal_entries_user_entry_date",
        "journal_entries",
        ["user_id", sa.text("entry_date DESC")],
        unique=False,
    )
    op.create_index(
        "ix_journal_entries_tags_gin",
        "journal_entries",
        ["tags"],
        unique=False,
        postgresql_using="gin",
    )

    op.create_table(
        "exercises",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("slug", sa.String(length=80), nullable=False),
        sa.Column("title", sa.String(length=120), nullable=False),
        sa.Column("category", sa.String(length=32), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("duration_seconds", sa.Integer(), nullable=False),
        sa.Column(
            "instructions",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "category IN ('breathing', 'mindfulness', 'relaxation')",
            name=op.f("ck_exercises_exercise_category_valid"),
        ),
        sa.CheckConstraint(
            "duration_seconds > 0",
            name=op.f("ck_exercises_exercise_duration_positive"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_exercises")),
        sa.UniqueConstraint("slug", name=op.f("uq_exercises_slug")),
    )

    op.create_table(
        "exercise_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("exercise_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "completed_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("local_date", sa.Date(), nullable=False),
        sa.Column("timezone_at_entry", sa.String(length=64), nullable=False),
        sa.Column("duration_seconds", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "duration_seconds > 0",
            name=op.f("ck_exercise_logs_exercise_log_duration_positive"),
        ),
        sa.ForeignKeyConstraint(
            ["exercise_id"],
            ["exercises.id"],
            name=op.f("fk_exercise_logs_exercise_id_exercises"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_exercise_logs_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_exercise_logs")),
    )
    op.create_index(
        "ix_exercise_logs_user_completed_at",
        "exercise_logs",
        ["user_id", sa.text("completed_at DESC")],
        unique=False,
    )
    op.create_index(
        "ix_exercise_logs_user_local_date",
        "exercise_logs",
        ["user_id", sa.text("local_date DESC")],
        unique=False,
    )

    op.create_table(
        "achievements",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("code", sa.String(length=64), nullable=False),
        sa.Column("title", sa.String(length=120), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("criteria_type", sa.String(length=64), nullable=False),
        sa.Column("threshold", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "threshold > 0",
            name=op.f("ck_achievements_achievement_threshold_positive"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_achievements")),
        sa.UniqueConstraint("code", name=op.f("uq_achievements_code")),
    )

    op.create_table(
        "user_achievements",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("achievement_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "unlocked_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["achievement_id"],
            ["achievements.id"],
            name=op.f("fk_user_achievements_achievement_id_achievements"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_user_achievements_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_user_achievements")),
        sa.UniqueConstraint(
            "user_id",
            "achievement_id",
            name="uq_user_achievements_user_achievement",
        ),
    )
    op.create_index(
        "ix_user_achievements_user_id",
        "user_achievements",
        ["user_id"],
        unique=False,
    )

    conn = op.get_bind()
    for spec in EXERCISE_SEED_DATA:
        conn.execute(
            sa.text(
                """
                INSERT INTO exercises (
                    id, slug, title, category, description,
                    duration_seconds, instructions, is_active
                )
                VALUES (
                    :id, :slug, :title, :category, :description,
                    :duration_seconds, CAST(:instructions AS jsonb), :is_active
                )
                ON CONFLICT (slug) DO NOTHING
                """
            ),
            {
                "id": uuid.uuid4(),
                "slug": spec["slug"],
                "title": spec["title"],
                "category": spec["category"],
                "description": spec["description"],
                "duration_seconds": spec["duration_seconds"],
                "instructions": json.dumps(spec["instructions"]),
                "is_active": spec["is_active"],
            },
        )

    for ach in ACHIEVEMENT_SEED_DATA:
        conn.execute(
            sa.text(
                """
                INSERT INTO achievements (id, code, title, description, criteria_type, threshold)
                VALUES (:id, :code, :title, :description, :criteria_type, :threshold)
                ON CONFLICT (code) DO NOTHING
                """
            ),
            {
                "id": uuid.uuid4(),
                "code": ach["code"],
                "title": ach["title"],
                "description": ach["description"],
                "criteria_type": ach["criteria_type"],
                "threshold": ach["threshold"],
            },
        )


def downgrade() -> None:
    """Drop wellness, toolkit, and achievement tables."""
    op.drop_index("ix_user_achievements_user_id", table_name="user_achievements")
    op.drop_table("user_achievements")
    op.drop_table("achievements")
    op.drop_index("ix_exercise_logs_user_local_date", table_name="exercise_logs")
    op.drop_index("ix_exercise_logs_user_completed_at", table_name="exercise_logs")
    op.drop_table("exercise_logs")
    op.drop_table("exercises")
    op.drop_index("ix_journal_entries_tags_gin", table_name="journal_entries")
    op.drop_index("ix_journal_entries_user_entry_date", table_name="journal_entries")
    op.drop_table("journal_entries")
    op.drop_index("ix_mood_entries_user_recorded_at", table_name="mood_entries")
    op.drop_index("ix_mood_entries_user_local_date", table_name="mood_entries")
    op.drop_table("mood_entries")
