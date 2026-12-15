"""Create users, user_sessions, and refresh_tokens tables.

Revision ID: 0002_create_auth_tables
Revises: 0001_enable_btree_gist
Create Date: 2026-12-11 15:10:00

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "0002_create_auth_tables"
down_revision: str | Sequence[str] | None = "0001_enable_btree_gist"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create authentication and session family tables."""
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("display_name", sa.String(length=100), nullable=False),
        sa.Column(
            "timezone",
            sa.String(length=64),
            server_default=sa.text("'UTC'"),
            nullable=False,
        ),
        sa.Column(
            "theme_preference",
            sa.String(length=16),
            server_default=sa.text("'system'"),
            nullable=False,
        ),
        sa.Column(
            "is_active",
            sa.Boolean(),
            server_default=sa.true(),
            nullable=False,
        ),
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
            "theme_preference IN ('system', 'light', 'dark')",
            name=op.f("ck_users_theme_preference_valid"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
    )
    op.create_index(op.f("ix_users_email"), "users", ["email"], unique=True)

    op.create_table(
        "user_sessions",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_reason", sa.String(length=64), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_user_sessions_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_user_sessions")),
        sa.UniqueConstraint("id", "user_id", name="uq_user_sessions_id_user_id"),
    )
    op.create_index(
        "ix_user_sessions_user_revoked",
        "user_sessions",
        ["user_id", "revoked_at"],
        unique=False,
    )

    op.create_table(
        "refresh_tokens",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("token_hash", sa.String(length=128), nullable=False),
        sa.Column("parent_token_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("replaced_by_token_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "parent_token_id IS NULL OR parent_token_id <> id",
            name=op.f("ck_refresh_tokens_rt_parent_not_self"),
        ),
        sa.CheckConstraint(
            "replaced_by_token_id IS NULL OR replaced_by_token_id <> id",
            name=op.f("ck_refresh_tokens_rt_replaced_not_self"),
        ),
        sa.ForeignKeyConstraint(
            ["parent_token_id", "session_id", "user_id"],
            [
                "refresh_tokens.id",
                "refresh_tokens.session_id",
                "refresh_tokens.user_id",
            ],
            name="fk_refresh_tokens_parent_session_user",
        ),
        sa.ForeignKeyConstraint(
            ["replaced_by_token_id", "session_id", "user_id"],
            [
                "refresh_tokens.id",
                "refresh_tokens.session_id",
                "refresh_tokens.user_id",
            ],
            name="fk_refresh_tokens_replaced_session_user",
        ),
        sa.ForeignKeyConstraint(
            ["session_id", "user_id"],
            ["user_sessions.id", "user_sessions.user_id"],
            name="fk_refresh_tokens_session_user",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_refresh_tokens")),
        sa.UniqueConstraint(
            "id", "session_id", "user_id", name="uq_refresh_tokens_id_session_user"
        ),
        sa.UniqueConstraint("token_hash", name=op.f("uq_refresh_tokens_token_hash")),
    )
    op.create_index(
        "ix_refresh_tokens_session_created",
        "refresh_tokens",
        ["session_id", sa.text("created_at DESC")],
        unique=False,
    )
    op.create_index(
        "uq_rt_parent_not_null",
        "refresh_tokens",
        ["parent_token_id"],
        unique=True,
        postgresql_where=sa.text("parent_token_id IS NOT NULL"),
    )
    op.create_index(
        "uq_rt_replaced_by_not_null",
        "refresh_tokens",
        ["replaced_by_token_id"],
        unique=True,
        postgresql_where=sa.text("replaced_by_token_id IS NOT NULL"),
    )


def downgrade() -> None:
    """Drop authentication and session family tables."""
    op.drop_index("uq_rt_replaced_by_not_null", table_name="refresh_tokens")
    op.drop_index("uq_rt_parent_not_null", table_name="refresh_tokens")
    op.drop_index("ix_refresh_tokens_session_created", table_name="refresh_tokens")
    op.drop_table("refresh_tokens")
    op.drop_index("ix_user_sessions_user_revoked", table_name="user_sessions")
    op.drop_table("user_sessions")
    op.drop_index(op.f("ix_users_email"), table_name="users")
    op.drop_table("users")
