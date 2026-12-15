import logging
import uuid
from collections.abc import Generator
from datetime import UTC, datetime

import pytest
from fastapi import FastAPI, Header, HTTPException, status
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete
from sqlalchemy.orm import Session, sessionmaker

import app.models.user  # noqa: F401
import app.models.wellness  # noqa: F401
from app.api.v1.routes import dashboard, exercises, insights, journals, moods, progress
from app.database.base import Base
from app.database.session import get_db
from app.main import create_app
from app.models.user import User


def _build_wellness_test_app() -> FastAPI:
    app = create_app()
    existing_paths = {getattr(route, "path", "") for route in app.routes}
    for subrouter, probe_path in (
        (moods.router, "/api/v1/moods"),
        (journals.router, "/api/v1/journals"),
        (exercises.router, "/api/v1/exercises"),
        (progress.router, "/api/v1/progress/summary"),
        (insights.router, "/api/v1/insights/summary"),
        (dashboard.router, "/api/v1/dashboard/today"),
    ):
        if probe_path not in existing_paths:
            app.include_router(subrouter, prefix="/api/v1")
    return app


@pytest.fixture(scope="module")
def _ensure_wellness_schema(test_db_engine: Engine) -> Generator[None]:
    """Create wellness & user tables if not yet migrated, cleaning up unmigrated tables."""
    from sqlalchemy import inspect

    inspector = inspect(test_db_engine)
    existing_before = set(inspector.get_table_names())
    Base.metadata.create_all(bind=test_db_engine, checkfirst=True)
    yield
    created_tables = [
        table
        for table in reversed(Base.metadata.sorted_tables)
        if table.name not in existing_before
    ]
    if created_tables and "alembic_version" not in existing_before:
        Base.metadata.drop_all(bind=test_db_engine, tables=created_tables)


@pytest.fixture
def db_session(
    test_db_engine: Engine,
    _ensure_wellness_schema: None,
) -> Generator[Session]:
    """Provide a PostgreSQL session backed by test_db_engine."""
    factory = sessionmaker(autocommit=False, autoflush=False, bind=test_db_engine)
    session = factory()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def two_users(db_session: Session) -> Generator[tuple[User, User]]:
    """Create two isolated test users and cascade-delete them after the test."""
    user_a = User(
        id=uuid.uuid4(),
        email=f"wellness-a-{uuid.uuid4().hex[:8]}@example.com",
        password_hash="not-used-in-override",
        display_name="Alice",
        timezone="Asia/Tokyo",
        theme_preference="light",
        is_active=True,
    )
    user_b = User(
        id=uuid.uuid4(),
        email=f"wellness-b-{uuid.uuid4().hex[:8]}@example.com",
        password_hash="not-used-in-override",
        display_name="Bob",
        timezone="America/New_York",
        theme_preference="dark",
        is_active=True,
    )
    db_session.add_all([user_a, user_b])
    db_session.commit()
    db_session.refresh(user_a)
    db_session.refresh(user_b)
    try:
        yield user_a, user_b
    finally:
        db_session.execute(delete(User).where(User.id.in_([user_a.id, user_b.id])))
        db_session.commit()


@pytest.fixture
def client(
    db_session: Session,
    two_users: tuple[User, User],
) -> Generator[TestClient]:
    """Return TestClient with DB override and header-selectable authenticated user."""
    user_a, user_b = two_users
    users_by_id = {str(user_a.id): user_a, str(user_b.id): user_b}
    app = _build_wellness_test_app()

    def override_get_db() -> Generator[Session]:
        yield db_session

    def override_current_user(
        x_test_user_id: str | None = Header(default=None),
    ) -> User:
        if x_test_user_id is None:
            return user_a
        matched = users_by_id.get(x_test_user_id)
        if matched is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Unknown test user",
            )
        db_session.refresh(matched)
        return matched

    app.dependency_overrides[get_db] = override_get_db
    for mod in (moods, journals, exercises, progress, insights, dashboard):
        app.dependency_overrides[mod.get_current_user] = override_current_user
    try:
        from app.core.dependencies import get_current_user as real_get_current_user

        app.dependency_overrides[real_get_current_user] = override_current_user
    except ImportError:
        pass

    with TestClient(app) as test_client:
        csrf_res = test_client.get("/api/v1/auth/csrf")
        if csrf_res.status_code == 200:
            test_client.headers["X-CSRF-Token"] = csrf_res.json()["csrf_token"]
        yield test_client


def test_mood_crud_filters_timezone_preservation_and_isolation(
    client: TestClient,
    db_session: Session,
    two_users: tuple[User, User],
) -> None:
    user_a, user_b = two_users
    expected_tokyo_date = datetime.now(UTC).astimezone(
        __import__("zoneinfo").ZoneInfo("Asia/Tokyo")
    ).date()

    # Reject out-of-range mood level and injected immutable fields
    assert (
        client.post("/api/v1/moods", json={"mood_level": 6}).status_code
        == status.HTTP_422_UNPROCESSABLE_CONTENT
    )
    assert (
        client.post(
            "/api/v1/moods",
            json={"mood_level": 4, "user_id": str(user_b.id)},
        ).status_code
        == status.HTTP_422_UNPROCESSABLE_CONTENT
    )

    create_resp = client.post(
        "/api/v1/moods",
        json={
            "mood_level": 4,
            "tags": ["Calm", "calm", "Focused"],
            "note": "Steady afternoon",
        },
    )
    assert create_resp.status_code == status.HTTP_201_CREATED
    created = create_resp.json()
    assert created["mood_level"] == 4
    assert created["mood_label"] == "Good"
    assert created["tags"] == ["Calm", "Focused"]
    assert created["timezone_at_entry"] == "Asia/Tokyo"
    assert created["local_date"] == expected_tokyo_date.isoformat()

    # Changing user.timezone must NOT rewrite historical local_date or timezone_at_entry
    user_a.timezone = "Pacific/Honolulu"
    db_session.commit()

    patch_resp = client.patch(
        f"/api/v1/moods/{created['id']}",
        json={"mood_level": 5, "note": "Updated note"},
    )
    assert patch_resp.status_code == status.HTTP_200_OK
    patched = patch_resp.json()
    assert patched["mood_level"] == 5
    assert patched["mood_label"] == "Great"
    assert patched["local_date"] == created["local_date"]
    assert patched["timezone_at_entry"] == "Asia/Tokyo"

    # Filter by tag and date range
    list_resp = client.get(
        "/api/v1/moods",
        params={
            "tag": "Calm",
            "start_date": created["local_date"],
            "end_date": created["local_date"],
        },
    )
    assert list_resp.status_code == status.HTTP_200_OK
    assert list_resp.json()["total"] == 1

    # Cross-user isolation returns 404
    b_headers = {"X-Test-User-Id": str(user_b.id)}
    assert client.get(f"/api/v1/moods/{created['id']}", headers=b_headers).status_code == 404
    assert (
        client.patch(
            f"/api/v1/moods/{created['id']}",
            json={"mood_level": 1},
            headers=b_headers,
        ).status_code
        == 404
    )
    assert client.delete(f"/api/v1/moods/{created['id']}", headers=b_headers).status_code == 404
    assert client.get("/api/v1/moods", headers=b_headers).json()["total"] == 0

    assert client.delete(f"/api/v1/moods/{created['id']}").status_code == 204
    assert client.get(f"/api/v1/moods/{created['id']}").status_code == 404


def test_journal_crud_search_privacy_and_isolation(
    client: TestClient,
    two_users: tuple[User, User],
    caplog: pytest.LogCaptureFixture,
) -> None:
    _, user_b = two_users
    secret_phrase = "PrivateSuperSecretJournalPhrase987"

    assert (
        client.post("/api/v1/journals", json={"content": "   "}).status_code
        == status.HTTP_422_UNPROCESSABLE_CONTENT
    )

    with caplog.at_level(logging.DEBUG):
        res1 = client.post(
            "/api/v1/journals",
            json={
                "title": "Evening Reflection",
                "content": f"{secret_phrase} and quiet tea.",
                "tags": ["Gratitude", "Evening"],
            },
        )
        assert res1.status_code == status.HTTP_201_CREATED
        j1 = res1.json()

        res2 = client.post(
            "/api/v1/journals",
            json={
                "title": "Morning Focus",
                "content": "100% ready for a walk.",
                "tags": ["Focus"],
            },
        )
        assert res2.status_code == status.HTTP_201_CREATED

    # Ensure journal content was never emitted to logs
    assert secret_phrase not in caplog.text

    # Case-insensitive search over title/content and LIKE wildcard escaping
    q_match = client.get("/api/v1/journals", params={"q": "quiet tea"})
    assert q_match.status_code == 200
    assert q_match.json()["total"] == 1
    assert q_match.json()["items"][0]["id"] == j1["id"]

    pct_match = client.get("/api/v1/journals", params={"q": "100%"})
    assert pct_match.status_code == 200
    assert pct_match.json()["total"] == 1

    tag_match = client.get("/api/v1/journals", params={"tag": "Gratitude"})
    assert tag_match.status_code == 200
    assert tag_match.json()["total"] == 1

    # Update keeps entry_date and timezone_at_entry immutable
    upd = client.patch(
        f"/api/v1/journals/{j1['id']}",
        json={"title": "Updated Title"},
    )
    assert upd.status_code == 200
    assert upd.json()["title"] == "Updated Title"
    assert upd.json()["entry_date"] == j1["entry_date"]
    assert upd.json()["timezone_at_entry"] == j1["timezone_at_entry"]

    # Cross-user isolation
    b_headers = {"X-Test-User-Id": str(user_b.id)}
    assert client.get(f"/api/v1/journals/{j1['id']}", headers=b_headers).status_code == 404
    assert (
        client.patch(
            f"/api/v1/journals/{j1['id']}",
            json={"content": "Tamper"},
            headers=b_headers,
        ).status_code
        == 404
    )
    assert client.delete(f"/api/v1/journals/{j1['id']}", headers=b_headers).status_code == 404


def test_exercises_progress_achievements_insights_and_dashboard_end_to_end(
    client: TestClient,
    two_users: tuple[User, User],
) -> None:
    _, user_b = two_users
    b_headers = {"X-Test-User-Id": str(user_b.id)}

    # Empty state: achievements = 0 unlocked, insights = empty factual observation
    empty_ach = client.get("/api/v1/progress/achievements").json()
    assert empty_ach["total_count"] == 6
    assert empty_ach["unlocked_count"] == 0

    empty_ins = client.get("/api/v1/insights/summary").json()
    assert empty_ins["mood_entries_count"] == 0
    assert empty_ins["average_mood"] is None
    assert empty_ins["observations"][0]["key"] == "empty_week"

    # Seeded 5 exercises
    ex_resp = client.get("/api/v1/exercises")
    assert ex_resp.status_code == 200
    ex_items = ex_resp.json()["items"]
    assert len(ex_items) == 5
    titles = {item["title"] for item in ex_items}
    assert {
        "Box Breathing (4-4-4-4)",
        "4-7-8 Calm Breathing",
        "5-4-3-2-1 Grounding",
        "Progressive Body Scan",
        "Mindful Check-in",
    } == titles

    breathing_ex = next(item for item in ex_items if item["slug"] == "box-breathing")
    log_resp = client.post(
        f"/api/v1/exercises/{breathing_ex['id']}/logs",
        json={"duration_seconds": 180},
    )
    assert log_resp.status_code == 201
    assert log_resp.json()["duration_seconds"] == 180

    assert client.post(f"/api/v1/exercises/{uuid.uuid4()}/logs").status_code == 404

    # Log a mood and journal for User A
    assert client.post("/api/v1/moods", json={"mood_level": 3, "tags": ["Calm"]}).status_code == 201
    assert (
        client.post(
            "/api/v1/journals",
            json={"title": "Check-in", "content": "Short mindful note"},
        ).status_code
        == 201
    )

    # Progress endpoints reflect real records
    summary = client.get("/api/v1/progress/summary", params={"range": "week"}).json()
    assert summary["mood_count"] == 1
    assert summary["average_mood"] == 3.0
    assert summary["journal_count"] == 1
    assert summary["exercise_sessions"] == 1
    assert summary["active_days"] == 1

    timeline = client.get("/api/v1/progress/mood-timeline", params={"days": 30}).json()
    assert timeline["total_entries"] == 1
    assert len(timeline["points"]) == 1

    heatmap = client.get("/api/v1/progress/heatmap", params={"days": 90}).json()
    assert heatmap["days"] == 90
    assert heatmap["active_days"] == 1
    assert heatmap["total_activities"] == 3

    habits_prog = client.get("/api/v1/progress/habits").json()
    assert "items" in habits_prog

    achievements = client.get("/api/v1/progress/achievements").json()
    unlocked_codes = {item["code"] for item in achievements["items"] if item["unlocked"]}
    assert unlocked_codes == {
        "first_mood_checkin",
        "first_journal_entry",
        "first_breathing_session",
    }

    # User B remains completely isolated
    assert client.get("/api/v1/exercises/logs", headers=b_headers).json()["total"] == 0
    b_ach = client.get("/api/v1/progress/achievements", headers=b_headers).json()
    assert b_ach["unlocked_count"] == 0

    # Insights and Dashboard aggregate cleanly
    insights_data = client.get("/api/v1/insights/summary").json()
    assert insights_data["mood_entries_count"] == 1
    assert insights_data["average_mood"] == 3.0
    assert insights_data["journal_entries_count"] == 1
    assert insights_data["exercise_sessions_count"] == 1

    dash = client.get("/api/v1/dashboard/today").json()
    assert dash["greeting_name"] == "Alice"
    assert dash["timezone"] == "Asia/Tokyo"
    assert dash["daily_progress"]["moods_logged_today"] == 1
    assert dash["daily_progress"]["journals_written_today"] == 1
    assert dash["daily_progress"]["exercises_completed_today"] == 1
    assert dash["latest_journal"]["title"] == "Check-in"
    assert dash["suggested_exercise"] is not None
    assert dash["weekly_insight_preview"]["mood_entries_count"] == 1
