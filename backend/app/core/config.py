from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

_PLACEHOLDER_SECRETS = frozenset(
    {
        "",
        "change_me",
        "change_me_to_a_long_random_secret",
        "secret",
    }
)


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "WellNest API"
    app_env: Literal["development", "test", "staging", "production"] = "development"
    app_host: str = "127.0.0.1"
    app_port: int = 8000
    log_level: str = "INFO"

    database_url: str = ""
    test_database_url: str = ""

    frontend_origin: str = "http://127.0.0.1:5173"
    static_dir: str = ""

    # Authentication & Cookie Settings
    secret_key: str = ""
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 14
    cookie_secure: bool = False
    cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    cookie_domain: str = ""
    auth_rate_limit_max_attempts: int = 20
    auth_rate_limit_window_seconds: int = 60
    allow_demo_login: bool = True

    def validate_security_settings(self) -> None:
        """Fail fast if insecure secrets or cookie settings are used in production/staging."""
        normalized_secret = self.secret_key.strip()
        if self.app_env in ("production", "staging"):
            if (
                normalized_secret.lower() in _PLACEHOLDER_SECRETS
                or normalized_secret.upper().startswith("CHANGE_ME")
                or len(normalized_secret) < 32
            ):
                raise RuntimeError(
                    "SECRET_KEY must be a non-placeholder secret of at least 32 characters "
                    "in staging/production."
                )
            if not self.cookie_secure:
                raise RuntimeError("COOKIE_SECURE must be True in staging/production.")
        elif not normalized_secret:
            raise RuntimeError("SECRET_KEY must be configured.")


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
