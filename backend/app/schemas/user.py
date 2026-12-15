import uuid
import zoneinfo
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

ThemePreference = Literal["system", "light", "dark"]
_VALID_TIMEZONES = frozenset(zoneinfo.available_timezones())


def validate_iana_timezone(value: str) -> str:
    """Validate and normalize an IANA timezone string."""
    cleaned = value.strip()
    if cleaned not in _VALID_TIMEZONES:
        raise ValueError(f"Unknown IANA timezone: {value!r}")
    return cleaned


def validate_non_blank_display_name(value: str) -> str:
    """Strip and validate a non-empty display name."""
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("Display name must not be blank.")
    if len(cleaned) > 100:
        raise ValueError("Display name must be at most 100 characters.")
    return cleaned


class UserResponse(BaseModel):
    """Publicly safe representation of an authenticated WellNest user."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    display_name: str
    timezone: str
    theme_preference: ThemePreference
    is_active: bool
    created_at: datetime
    updated_at: datetime


class UserUpdateRequest(BaseModel):
    """Partial update payload for user profile preferences."""

    display_name: str | None = Field(default=None, min_length=1, max_length=100)
    timezone: str | None = Field(default=None, min_length=1, max_length=64)
    theme_preference: ThemePreference | None = None

    @field_validator("display_name")
    @classmethod
    def _check_display_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return validate_non_blank_display_name(value)

    @field_validator("timezone")
    @classmethod
    def _check_timezone(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return validate_iana_timezone(value)


class UserDeleteRequest(BaseModel):
    """Confirmation payload required to permanently delete an account."""

    password: str = Field(min_length=1, max_length=128)
    confirm_delete: bool

    @field_validator("confirm_delete")
    @classmethod
    def _must_confirm(cls, value: bool) -> bool:
        if value is not True:
            raise ValueError("confirm_delete must be true to permanently delete your account.")
        return value


class UserExportUserSchema(BaseModel):
    """User profile slice included in the JSON data export."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    display_name: str
    timezone: str
    theme_preference: ThemePreference
    created_at: datetime
    updated_at: datetime


class UserExportResponse(BaseModel):
    """Complete single-archive JSON export of a user's WellNest records."""

    exported_at: datetime
    user: UserExportUserSchema
    mood_entries: list[dict[str, Any]] = Field(default_factory=list)
    journal_entries: list[dict[str, Any]] = Field(default_factory=list)
    habits: list[dict[str, Any]] = Field(default_factory=list)
    exercise_logs: list[dict[str, Any]] = Field(default_factory=list)
    achievements: list[dict[str, Any]] = Field(default_factory=list)
