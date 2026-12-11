from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app


def test_static_spa_serving_does_not_shadow_api_routes(
    tmp_path: Path, monkeypatch
) -> None:
    dist_dir = tmp_path / "dist"
    assets_dir = dist_dir / "assets"
    assets_dir.mkdir(parents=True)
    (dist_dir / "index.html").write_text("<html><body>WellNest SPA</body></html>")
    (assets_dir / "app.js").write_text("console.log('ok');")

    monkeypatch.setenv("STATIC_DIR", str(dist_dir))
    get_settings.cache_clear()

    app = create_app()
    client = TestClient(app)

    spa_res = client.get("/wellness")
    assert spa_res.status_code == 200
    assert "WellNest SPA" in spa_res.text

    asset_res = client.get("/assets/app.js")
    assert asset_res.status_code == 200
    assert "console.log" in asset_res.text

    api_res = client.get("/api/v1/features")
    assert api_res.status_code == 200
    assert "features" in api_res.json()

    missing_api = client.get("/api/v1/nonexistent")
    assert missing_api.status_code == 404
