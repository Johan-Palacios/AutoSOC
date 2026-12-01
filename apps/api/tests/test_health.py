from fastapi.testclient import TestClient

from autosoc.config import Settings
from autosoc.main import create_app


def test_health_and_request_id():
    settings = Settings(database_url="sqlite://", oidc_issuer="http://localhost", oidc_audience="test", environment="test")
    with TestClient(create_app(settings)) as client:
        response = client.get("/api/v1/health/live")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}
        assert response.headers["X-Request-ID"]
        assert client.get("/api/v1/health/ready").status_code == 200


def test_readiness_failure_is_sanitized():
    settings = Settings(database_url="sqlite:////no-such-directory/database.db", oidc_issuer="http://localhost",
                        oidc_audience="test", environment="test")
    with TestClient(create_app(settings)) as client:
        response = client.get("/api/v1/health/ready")
        assert response.status_code == 503
        assert response.headers["content-type"].startswith("application/problem+json")
        assert "no-such-directory" not in response.text
