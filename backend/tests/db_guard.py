from collections.abc import Mapping
from urllib.parse import urlparse

ALLOWED_TEST_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})


def validate_test_database_environment(env: Mapping[str, str]) -> str:
    """Validate that test execution is strictly isolated to a local *_test database.

    Requires APP_ENV == "test" and TEST_DATABASE_URL explicitly configured.
    Never falls back to DATABASE_URL.
    """
    app_env = env.get("APP_ENV")
    if app_env != "test":
        raise RuntimeError(
            f"Unsafe test environment: APP_ENV must equal 'test' (got {app_env!r})."
        )

    test_db_url = env.get("TEST_DATABASE_URL", "").strip()
    if not test_db_url:
        raise RuntimeError(
            "TEST_DATABASE_URL is required for tests and never falls back to DATABASE_URL."
        )

    prod_db_url = env.get("DATABASE_URL", "").strip()
    if prod_db_url and test_db_url == prod_db_url:
        raise RuntimeError(
            "Unsafe test configuration: TEST_DATABASE_URL must not match DATABASE_URL."
        )

    parsed = urlparse(test_db_url)
    if not parsed.scheme.startswith("postgresql"):
        raise RuntimeError(
            f"TEST_DATABASE_URL must target PostgreSQL (got scheme {parsed.scheme!r})."
        )

    hostname = (parsed.hostname or "").lower()
    if hostname not in ALLOWED_TEST_HOSTS:
        raise RuntimeError(
            f"Unsafe test host {hostname!r}: tests may only connect to local hosts."
        )

    db_name = parsed.path.lstrip("/")
    if not db_name.endswith("_test"):
        raise RuntimeError(
            f"Unsafe test database name {db_name!r}: test database name must end with '_test'."
        )

    return test_db_url
