from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_liveness_endpoint() -> None:
    response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "alive"}


def test_asset_routes_require_identity() -> None:
    response = client.get("/api/v1/assets")
    assert response.status_code == 401
