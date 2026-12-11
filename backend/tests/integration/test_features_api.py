from fastapi.testclient import TestClient

from app.main import create_app


def test_features_endpoint_returns_centralized_catalog() -> None:
    app = create_app()
    client = TestClient(app)

    response = client.get("/api/v1/features")

    assert response.status_code == 200
    payload = response.json()
    features = {item["key"]: item for item in payload["features"]}

    assert features["habit_engine"]["state"] == "available"
    assert features["habit_engine"]["enabled"] is True

    assert features["ai_insights"]["state"] == "coming_soon"
    assert features["ai_insights"]["enabled"] is False

    assert features["wearable_sync"]["state"] == "planned"
    assert features["wearable_sync"]["enabled"] is False
