from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.database.guard import validate_test_database_environment

_engine: Engine | None = None
_session_local: sessionmaker[Session] | None = None


def normalize_postgres_url(url: str) -> str:
    """Normalize postgres:// or postgresql:// URLs to use the psycopg v3 driver."""
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url.removeprefix("postgres://")
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url.removeprefix("postgresql://")
    return url


def get_active_database_url() -> str:
    """Resolve the active DB URL; never falls back to DATABASE_URL when APP_ENV=test."""
    settings = get_settings()
    if settings.app_env == "test":
        validated = validate_test_database_environment(
            {
                "APP_ENV": settings.app_env,
                "TEST_DATABASE_URL": settings.test_database_url,
                "DATABASE_URL": settings.database_url,
            }
        )
        return normalize_postgres_url(validated)
    if not settings.database_url:
        raise RuntimeError("DATABASE_URL is not configured.")
    return normalize_postgres_url(settings.database_url)


def get_engine() -> Engine:
    """Return lazily initialized SQLAlchemy engine."""
    global _engine
    if _engine is None:
        _engine = create_engine(
            get_active_database_url(),
            pool_pre_ping=True,
        )
    return _engine


def get_session_factory() -> sessionmaker[Session]:
    """Return lazily initialized sessionmaker."""
    global _session_local
    if _session_local is None:
        _session_local = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=get_engine(),
        )
    return _session_local


def reset_database_engine() -> None:
    """Dispose cached engine/sessionmaker (used after config changes or in test teardown)."""
    global _engine, _session_local
    if _engine is not None:
        _engine.dispose()
    _engine = None
    _session_local = None


def get_db() -> Generator[Session]:
    """FastAPI dependency yielding a scoped database session."""
    db = get_session_factory()()
    try:
        yield db
    finally:
        db.close()


def check_database_health() -> tuple[bool, str | None]:
    """Check PostgreSQL connectivity using SELECT 1 without exposing sensitive details."""
    try:
        engine = get_engine()
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True, None
    except RuntimeError as exc:
        return False, str(exc)
    except Exception:
        return False, "Database connection failed"
