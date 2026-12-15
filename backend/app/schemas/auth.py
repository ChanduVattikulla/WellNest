from pydantic import BaseModel, EmailStr, Field, field_validator

from app.schemas.user import (
    UserResponse,
    validate_iana_timezone,
    validate_non_blank_display_name,
)


def validate_password_complexity(value: str) -> str:
    """Enforce baseline password complexity (8-128 chars, letter + digit)."""
    if len(value) < 8 or len(value) > 128:
        raise ValueError("Password must be between 8 and 128 characters.")
    if not any(ch.isalpha() for ch in value) or not any(ch.isdigit() for ch in value):
        raise ValueError("Password must include at least one letter and one number.")
    return value


class RegisterRequest(BaseModel):
    """Account registration payload."""

    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    display_name: str = Field(min_length=1, max_length=100)
    timezone: str = Field(default="UTC", min_length=1, max_length=64)

    @field_validator("email")
    @classmethod
    def _normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()

    @field_validator("password")
    @classmethod
    def _check_password(cls, value: str) -> str:
        return validate_password_complexity(value)

    @field_validator("display_name")
    @classmethod
    def _check_display_name(cls, value: str) -> str:
        return validate_non_blank_display_name(value)

    @field_validator("timezone")
    @classmethod
    def _check_timezone(cls, value: str) -> str:
        return validate_iana_timezone(value)


class LoginRequest(BaseModel):
    """Email and password login payload."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def _normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()


class ChangePasswordRequest(BaseModel):
    """Password change payload requiring current password verification."""

    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def _check_new_password(cls, value: str) -> str:
        return validate_password_complexity(value)


class AuthResponse(BaseModel):
    """Response returned on successful login, registration, or session refresh."""

    user: UserResponse


class CsrfResponse(BaseModel):
    """Response returned by GET /api/v1/auth/csrf."""

    csrf_token: str


class MessageResponse(BaseModel):
    """Generic status message response."""

    detail: str
