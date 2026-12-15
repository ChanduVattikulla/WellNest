from __future__ import annotations

import uuid
from datetime import datetime

import sqlalchemy as sa
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class User(Base):
    """WellNest registered user account."""

    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    display_name: Mapped[str] = mapped_column(String(100), nullable=False)
    timezone: Mapped[str] = mapped_column(
        String(64), nullable=False, server_default=sa.text("'UTC'")
    )
    theme_preference: Mapped[str] = mapped_column(
        String(16), nullable=False, server_default=sa.text("'system'")
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=sa.true()
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    sessions: Mapped[list[UserSession]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )

    __table_args__ = (
        CheckConstraint(
            "theme_preference IN ('system', 'light', 'dark')",
            name="theme_preference_valid",
        ),
    )


class UserSession(Base):
    """Authentication session / refresh-token family root."""

    __tablename__ = "user_sessions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    revoked_reason: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    user: Mapped[User] = relationship(back_populates="sessions")
    refresh_tokens: Mapped[list[RefreshToken]] = relationship(
        back_populates="session", cascade="all, delete-orphan", passive_deletes=True
    )

    __table_args__ = (
        UniqueConstraint("id", "user_id", name="uq_user_sessions_id_user_id"),
        Index("ix_user_sessions_user_revoked", "user_id", "revoked_at"),
    )


class RefreshToken(Base):
    """Single-use refresh token belonging to a user session family."""

    __tablename__ = "refresh_tokens"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    session_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    token_hash: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    parent_token_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True
    )
    replaced_by_token_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True
    )
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    session: Mapped[UserSession] = relationship(
        back_populates="refresh_tokens",
        foreign_keys=[session_id, user_id],
        overlaps="refresh_tokens",
    )

    __table_args__ = (
        UniqueConstraint(
            "id", "session_id", "user_id", name="uq_refresh_tokens_id_session_user"
        ),
        ForeignKeyConstraint(
            ["session_id", "user_id"],
            ["user_sessions.id", "user_sessions.user_id"],
            ondelete="CASCADE",
            name="fk_refresh_tokens_session_user",
        ),
        ForeignKeyConstraint(
            ["parent_token_id", "session_id", "user_id"],
            ["refresh_tokens.id", "refresh_tokens.session_id", "refresh_tokens.user_id"],
            name="fk_refresh_tokens_parent_session_user",
        ),
        ForeignKeyConstraint(
            ["replaced_by_token_id", "session_id", "user_id"],
            ["refresh_tokens.id", "refresh_tokens.session_id", "refresh_tokens.user_id"],
            name="fk_refresh_tokens_replaced_session_user",
        ),
        CheckConstraint(
            "parent_token_id IS NULL OR parent_token_id <> id",
            name="rt_parent_not_self",
        ),
        CheckConstraint(
            "replaced_by_token_id IS NULL OR replaced_by_token_id <> id",
            name="rt_replaced_not_self",
        ),
        Index(
            "uq_rt_parent_not_null",
            "parent_token_id",
            unique=True,
            postgresql_where=sa.text("parent_token_id IS NOT NULL"),
        ),
        Index(
            "uq_rt_replaced_by_not_null",
            "replaced_by_token_id",
            unique=True,
            postgresql_where=sa.text("replaced_by_token_id IS NOT NULL"),
        ),
        Index("ix_refresh_tokens_session_created", "session_id", sa.text("created_at DESC")),
    )
