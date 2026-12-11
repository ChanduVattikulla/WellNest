import pytest

from app.core.config import get_settings
from app.database.session import get_active_database_url, normalize_postgres_url
from tests.db_guard import validate_test_database_environment


def test_guard_rejects_non_test_app_env() -> None:
    for bad_env in ("development", "staging", "production", "", "TEST"):
        env = {
            "APP_ENV": bad_env,
            "TEST_DATABASE_URL": "postgresql+psycopg://user:pass@localhost:5432/wellnest_test",
        }
        with pytest.raises(RuntimeError, match="APP_ENV must equal 'test'"):
            validate_test_database_environment(env)


def test_guard_rejects_missing_test_db_url_without_database_url_fallback() -> None:
    env = {
        "APP_ENV": "test",
        "DATABASE_URL": "postgresql+psycopg://user:pass@localhost:5432/wellnest_dev",
    }
    with pytest.raises(RuntimeError, match="never falls back to DATABASE_URL"):
        validate_test_database_environment(env)


def test_guard_rejects_matching_database_url() -> None:
    url = "postgresql+psycopg://user:pass@localhost:5432/wellnest_test"
    env = {
        "APP_ENV": "test",
        "DATABASE_URL": url,
        "TEST_DATABASE_URL": url,
    }
    with pytest.raises(RuntimeError, match="must not match DATABASE_URL"):
        validate_test_database_environment(env)


def test_guard_rejects_remote_host() -> None:
    env = {
        "APP_ENV": "test",
        "TEST_DATABASE_URL": "postgresql+psycopg://user:pass@db.prod.example.com:5432/wellnest_test",
    }
    with pytest.raises(RuntimeError, match="Unsafe test host"):
        validate_test_database_environment(env)


def test_guard_rejects_database_without_test_suffix() -> None:
    env = {
        "APP_ENV": "test",
        "TEST_DATABASE_URL": "postgresql+psycopg://user:pass@localhost:5432/wellnest_prod",
    }
    with pytest.raises(RuntimeError, match="must end with '_test'"):
        validate_test_database_environment(env)


def test_guard_accepts_safe_local_test_database() -> None:
    url = "postgresql+psycopg://user:pass@localhost:5432/wellnest_test"
    env = {
        "APP_ENV": "test",
        "DATABASE_URL": "postgresql+psycopg://user:pass@localhost:5432/wellnest_dev",
        "TEST_DATABASE_URL": url,
    }
    assert validate_test_database_environment(env) == url


def test_session_resolver_never_falls_back_to_database_url(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv(
        "DATABASE_URL", "postgresql+psycopg://user:pass@localhost:5432/wellnest_dev"
    )
    monkeypatch.setenv("TEST_DATABASE_URL", "")
    get_settings.cache_clear()

    with pytest.raises(RuntimeError, match="never falls back to DATABASE_URL"):
        get_active_database_url()


def test_session_resolver_rejects_non_test_suffix_in_test_mode(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv(
        "TEST_DATABASE_URL", "postgresql+psycopg://user:pass@localhost:5432/wellnest_dev"
    )
    get_settings.cache_clear()

    with pytest.raises(RuntimeError, match="must end with '_test'"):
        get_active_database_url()


def test_normalize_postgres_url_converts_render_schemes() -> None:
    assert (
        normalize_postgres_url("postgres://u:p@host:5432/wellnest")
        == "postgresql+psycopg://u:p@host:5432/wellnest"
    )
    assert (
        normalize_postgres_url("postgresql://u:p@host:5432/wellnest")
        == "postgresql+psycopg://u:p@host:5432/wellnest"
    )
    assert (
        normalize_postgres_url("postgresql+psycopg://u:p@host:5432/wellnest")
        == "postgresql+psycopg://u:p@host:5432/wellnest"
    )
