from fastapi.testclient import TestClient

from autosoc.config import Settings
from autosoc.main import create_app


def test_health_and_request_id():
    settings = Settings(
        database_url="sqlite://",
        oidc_issuer="http://localhost",
        oidc_audience="test",
        environment="test",
    )
    with TestClient(create_app(settings)) as client:
        response = client.get("/api/v1/health/live")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}
        assert response.headers["X-Request-ID"]
        assert client.get("/api/v1/health/ready").status_code == 200


def test_readiness_failure_is_sanitized():
    settings = Settings(
        database_url="sqlite:////no-such-directory/database.db",
        oidc_issuer="http://localhost",
        oidc_audience="test",
        environment="test",
    )
    with TestClient(create_app(settings)) as client:
        response = client.get("/api/v1/health/ready")
        assert response.status_code == 503
        assert response.headers["content-type"].startswith("application/problem+json")
        assert "no-such-directory" not in response.text


def test_dashboard_fallback_never_masks_api_or_missing_assets(tmp_path):
    (tmp_path / "index.html").write_text("<h1>AutoSOC</h1>")
    (tmp_path / "app.js").write_text("export {}")
    settings = Settings(
        database_url="sqlite://",
        oidc_issuer="http://localhost",
        oidc_audience="test",
        environment="test",
        dashboard_directory=str(tmp_path),
    )
    with TestClient(create_app(settings)) as client:
        page = client.get("/cases/abc")
        assert page.text == "<h1>AutoSOC</h1>"
        assert "frame-ancestors 'none'" in page.headers["content-security-policy"]
        assert "script-src 'self'" in page.headers["content-security-policy"]
        assert page.headers["x-frame-options"] == "DENY"
        assert page.headers["x-content-type-options"] == "nosniff"
        assert page.headers["referrer-policy"] == "no-referrer"
        asset = client.get("/app.js")
        assert asset.text == "export {}"
        assert "object-src 'none'" in asset.headers["content-security-policy"]
        assert client.get("/missing.js").status_code == 404
        assert client.get("/api/v1/nonexistent").status_code == 404


def test_production_disables_openapi():
    settings = Settings(
        database_url="postgresql+psycopg://autosoc_f01_api@localhost/db?sslmode=verify-full",
        oidc_issuer="https://issuer.test",
        oidc_audience="api",
        oidc_human_clients=frozenset({"bff"}),
        environment="production",
    )
    with TestClient(create_app(settings)) as client:
        for path in ("/docs", "/redoc", "/openapi.json"):
            assert client.get(path).status_code == 404
