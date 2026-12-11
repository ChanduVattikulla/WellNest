import os
from collections.abc import Generator

import pytest
from sqlalchemy import Engine, create_engine, text

from app.core.config import get_settings
from app.database.session import reset_database_engine
from tests.db_guard import validate_test_database_environment


@pytest.fixture(scope="session")
def guarded_test_database_url() -> str:
    """Validate and return TEST_DATABASE_URL before any DB connection or migration."""
    return validate_test_database_environment(os.environ)


@pytest.fixture(scope="session")
def test_db_engine(guarded_test_database_url: str) -> Generator[Engine]:
    """Create a PostgreSQL test engine only after strict test-DB guard checks pass."""
    engine = create_engine(guarded_test_database_url, pool_pre_ping=True)
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    yield engine
    engine.dispose()


@pytest.fixture(autouse=True)
def _reset_settings_cache() -> Generator[None]:
    """Keep cached settings and lazy engines isolated across tests."""
    get_settings.cache_clear()
    reset_database_engine()
    yield
    get_settings.cache_clear()
    reset_database_engine()
