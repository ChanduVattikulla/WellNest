import os
from collections.abc import Generator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from dotenv import dotenv_values
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.database.session import normalize_postgres_url, reset_database_engine
from app.main import create_app
from tests.db_guard import validate_test_database_environment

BACKEND_DIR = Path(__file__).resolve().parents[1]
BACKEND_ENV_PATH = BACKEND_DIR / ".env"
REPO_ROOT_ENV_PATH = BACKEND_DIR.parent / ".env"
_PRESERVED_STATIC_TABLES = frozenset({"alembic_version", "exercises", "achievements"})


def _load_test_database_url_from_dotenv() -> str | None:
    """Read TEST_DATABASE_URL (never DATABASE_URL) from local .env when unset in os.environ."""
    for env_path in (BACKEND_ENV_PATH, REPO_ROOT_ENV_PATH):
        if env_path.is_file():
            values = dotenv_values(env_path)
            raw = (values.get("TEST_DATABASE_URL") or "").strip()
            if raw:
                return raw
    return None


def _truncate_user_tables(engine: Engine) -> None:
    """Clean all transactional/user-owned tables in PostgreSQL between tests."""
    with engine.begin() as conn:
        rows = conn.execute(
            text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
        ).scalars()
        tables = [name for name in rows if name not in _PRESERVED_STATIC_TABLES]
        if tables:
            quoted = ", ".join(f'"{name}"' for name in sorted(tables))
            conn.execute(text(f"TRUNCATE TABLE {quoted} RESTART IDENTITY CASCADE"))


@pytest.fixture(scope="session")
def guarded_test_database_url() -> str:
    """Validate and return normalized TEST_DATABASE_URL before any DB connection or migration."""
    if os.environ.get("APP_ENV") == "test" and not os.environ.get("TEST_DATABASE_URL", "").strip():
        dotenv_url = _load_test_database_url_from_dotenv()
        if dotenv_url:
            os.environ["TEST_DATABASE_URL"] = dotenv_url

    validated = validate_test_database_environment(os.environ)
    normalized = normalize_postgres_url(validated)
    os.environ["TEST_DATABASE_URL"] = normalized
    return normalized


@pytest.fixture(scope="session")
def test_db_engine(guarded_test_database_url: str) -> Generator[Engine]:
    """Run Alembic migrations on wellnest_test and yield a PostgreSQL test engine."""
    alembic_cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    alembic_cfg.set_main_option(
        "sqlalchemy.url", guarded_test_database_url.replace("%", "%%")
    )
    command.upgrade(alembic_cfg, "head")

    engine = create_engine(guarded_test_database_url, pool_pre_ping=True)
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    yield engine
    engine.dispose()


@pytest.fixture
def clean_db(test_db_engine: Engine) -> Generator[None]:
    """Ensure every database-backed test starts and ends with clean tables."""
    _truncate_user_tables(test_db_engine)
    yield
    _truncate_user_tables(test_db_engine)


@pytest.fixture
def db_session(test_db_engine: Engine, clean_db: None) -> Generator[Session]:
    """Yield a clean SQLAlchemy Session connected to wellnest_test."""
    session_factory = sessionmaker(autocommit=False, autoflush=False, bind=test_db_engine)
    session = session_factory()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client(test_db_engine: Engine, clean_db: None) -> Generator[TestClient]:
    """Yield a FastAPI TestClient wired to the isolated wellnest_test database."""
    app = create_app()
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(autouse=True)
def _reset_settings_cache() -> Generator[None]:
    """Keep cached settings and lazy engines isolated across tests."""
    get_settings.cache_clear()
    reset_database_engine()
    yield
    get_settings.cache_clear()
    reset_database_engine()
