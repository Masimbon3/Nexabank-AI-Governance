from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import app

client = TestClient(app)


def test_authenticated_route_fails_closed_when_identity_is_not_configured(monkeypatch) -> None:
    get_settings.cache_clear()
    monkeypatch.setenv("OIDC_ISSUER", "")
    monkeypatch.setenv("OIDC_AUDIENCE", "")
    monkeypatch.setenv("OIDC_JWKS_URL", "")
    get_settings.cache_clear()

    response = client.get("/api/v1/assets", headers={"Authorization": "Bearer invalid"})

    assert response.status_code == 503
    assert response.json()["detail"] == "Identity provider is not configured"
    get_settings.cache_clear()
