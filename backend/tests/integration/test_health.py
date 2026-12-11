from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from app.main import create_app


def test_health_endpoint_reports_connected_postgres(test_db_engine: Engine) -> None:
    app = create_app()
    client = TestClient(app)

    response = client.get("/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["database"] == "connected"
    assert payload["environment"] == "test"

    with test_db_engine.connect() as conn:
        ext_row = conn.execute(
            text("SELECT name FROM pg_available_extensions WHERE name = 'btree_gist'")
        ).first()
        assert ext_row is not None
