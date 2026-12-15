import uuid
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.user import RefreshToken, User, UserSession


def _init_csrf(client: TestClient) -> str:
    res = client.get("/api/v1/auth/csrf")
    assert res.status_code == 200
    token = res.json()["csrf_token"]
    assert token
    return token


def _csrf_headers(csrf_token: str, origin: str | None = None) -> dict[str, str]:
    settings = get_settings()
    return {
        "X-CSRF-Token": csrf_token,
        "Origin": origin or settings.frontend_origin,
    }


def _register_and_login(
    client: TestClient,
    *,
    email: str = "alice@example.com",
    password: str = "StrongPass123",
    display_name: str = "Alice",
) -> str:
    csrf = _init_csrf(client)
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": password,
            "display_name": display_name,
            "timezone": "Asia/Kolkata",
        },
        headers=_csrf_headers(csrf),
    )
    assert res.status_code == 201, res.text
    return client.cookies.get("wellnest_csrf", csrf)


def test_csrf_and_origin_enforcement(client: TestClient) -> None:
    # Missing CSRF token fails with 403
    no_csrf = client.post(
        "/api/v1/auth/register",
        json={"email": "a@example.com", "password": "Password123", "display_name": "A"},
    )
    assert no_csrf.status_code == 403

    csrf = _init_csrf(client)
    # Wrong Origin fails with 403
    bad_origin = client.post(
        "/api/v1/auth/register",
        json={"email": "a@example.com", "password": "Password123", "display_name": "A"},
        headers=_csrf_headers(csrf, origin="https://evil.example.com"),
    )
    assert bad_origin.status_code == 403


def test_register_login_me_and_logout_lifecycle(client: TestClient) -> None:
    csrf = _register_and_login(client)

    me_res = client.get("/api/v1/auth/me")
    assert me_res.status_code == 200
    assert me_res.json()["email"] == "alice@example.com"
    assert me_res.json()["timezone"] == "Asia/Kolkata"

    logout_res = client.post("/api/v1/auth/logout", headers=_csrf_headers(csrf))
    assert logout_res.status_code == 200

    # Active-session check rejects previously issued access token after logout
    after_logout = client.get("/api/v1/auth/me")
    assert after_logout.status_code == 401

    # Re-login succeeds with fresh session
    csrf2 = _init_csrf(client)
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "StrongPass123"},
        headers=_csrf_headers(csrf2),
    )
    assert login_res.status_code == 200
    assert client.get("/api/v1/auth/me").status_code == 200


def test_refresh_rotation_and_reuse_detection_revokes_session(
    client: TestClient, db_session: Session
) -> None:
    csrf = _register_and_login(client)
    old_refresh = client.cookies.get("wellnest_refresh")
    old_access = client.cookies.get("wellnest_access")
    assert old_refresh and old_access

    # Valid rotation mints new refresh & access tokens
    refresh_res = client.post("/api/v1/auth/refresh", headers=_csrf_headers(csrf))
    assert refresh_res.status_code == 200
    new_refresh = client.cookies.get("wellnest_refresh")
    new_csrf = client.cookies.get("wellnest_csrf", csrf)
    assert new_refresh and new_refresh != old_refresh

    # Simulate attacker replaying the ALREADY-ROTATED refresh token
    client.cookies.set("wellnest_refresh", old_refresh)
    reuse_res = client.post("/api/v1/auth/refresh", headers=_csrf_headers(new_csrf))
    assert reuse_res.status_code == 401

    # Session must now be revoked in DB with revoked_reason='token_reuse'
    sessions = db_session.scalars(select(UserSession)).all()
    assert len(sessions) == 1
    assert sessions[0].revoked_at is not None
    assert sessions[0].revoked_reason == "token_reuse"

    # Legitimate rotated refresh token (with fresh CSRF) and old access JWT must fail
    legit_csrf = _init_csrf(client)
    client.cookies.set("wellnest_refresh", new_refresh)
    assert client.post("/api/v1/auth/refresh", headers=_csrf_headers(legit_csrf)).status_code == 401

    client.cookies.set("wellnest_access", old_access)
    assert client.get("/api/v1/auth/me").status_code == 401


def test_password_change_revokes_all_sessions(client: TestClient) -> None:
    csrf = _register_and_login(client)
    old_access = client.cookies.get("wellnest_access")
    assert old_access

    change_res = client.post(
        "/api/v1/auth/change-password",
        json={"current_password": "StrongPass123", "new_password": "NewStrongPass456"},
        headers=_csrf_headers(csrf),
    )
    assert change_res.status_code == 200

    # Old access cookie must be rejected
    client.cookies.set("wellnest_access", old_access)
    assert client.get("/api/v1/auth/me").status_code == 401

    # Old password fails; new password works
    csrf2 = _init_csrf(client)
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"email": "alice@example.com", "password": "StrongPass123"},
            headers=_csrf_headers(csrf2),
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"email": "alice@example.com", "password": "NewStrongPass456"},
            headers=_csrf_headers(csrf2),
        ).status_code
        == 200
    )


def test_profile_update_export_and_account_deletion(
    client: TestClient, db_session: Session
) -> None:
    csrf = _register_and_login(client)

    patch_res = client.patch(
        "/api/v1/users/me",
        json={"display_name": "Alice W.", "timezone": "UTC", "theme_preference": "dark"},
        headers=_csrf_headers(csrf),
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["display_name"] == "Alice W."
    assert patch_res.json()["theme_preference"] == "dark"

    export_res = client.get("/api/v1/users/me/export")
    assert export_res.status_code == 200
    export_json = export_res.json()
    assert export_json["user"]["email"] == "alice@example.com"
    assert "password_hash" not in export_json["user"]

    # Wrong password returns 400 and preserves account
    bad_del = client.request(
        "DELETE",
        "/api/v1/users/me",
        json={"password": "WrongPassword1", "confirm_delete": True},
        headers=_csrf_headers(csrf),
    )
    assert bad_del.status_code == 400

    del_res = client.request(
        "DELETE",
        "/api/v1/users/me",
        json={"password": "StrongPass123", "confirm_delete": True},
        headers=_csrf_headers(csrf),
    )
    assert del_res.status_code == 200
    assert db_session.scalars(select(User)).all() == []
    assert db_session.scalars(select(UserSession)).all() == []


def test_refresh_token_composite_db_constraints(db_session: Session) -> None:
    now = datetime.now(UTC)
    u1 = User(email="u1@example.com", password_hash="hash1", display_name="U1")
    u2 = User(email="u2@example.com", password_hash="hash2", display_name="U2")
    db_session.add_all([u1, u2])
    db_session.flush()

    s1 = UserSession(user_id=u1.id, expires_at=now + timedelta(days=7))
    s2 = UserSession(user_id=u2.id, expires_at=now + timedelta(days=7))
    db_session.add_all([s1, s2])
    db_session.flush()

    rt1 = RefreshToken(
        id=uuid.uuid4(),
        session_id=s1.id,
        user_id=u1.id,
        token_hash="hash_rt1",
        expires_at=now + timedelta(days=7),
    )
    db_session.add(rt1)
    db_session.commit()

    # Cross-user token referencing s1 with u2 must fail composite FK
    bad_owner_rt = RefreshToken(
        id=uuid.uuid4(),
        session_id=s1.id,
        user_id=u2.id,
        token_hash="hash_bad_owner",
        expires_at=now + timedelta(days=7),
    )
    db_session.add(bad_owner_rt)
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()

    # Cross-session parent_token_id must fail composite FK
    bad_parent_rt = RefreshToken(
        id=uuid.uuid4(),
        session_id=s2.id,
        user_id=u2.id,
        token_hash="hash_bad_parent",
        parent_token_id=rt1.id,
        expires_at=now + timedelta(days=7),
    )
    db_session.add(bad_parent_rt)
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()
