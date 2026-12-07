"""Regressions for identity paths that formerly escaped as uncorrelated HTTP 500."""

from uuid import UUID

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from autosoc.config import Settings
from autosoc.database import DatabaseSecurityError
from autosoc.main import create_app
from test_auth_http import client as client


@pytest.fixture
def app(tmp_path):
    secret, key = tmp_path / "client", tmp_path / "key"
    secret.write_text("synthetic-test-only-client-value" * 2)
    key.write_bytes(Fernet.generate_key())
    return create_app(
        Settings(
            environment="test",
            database_url="sqlite://",
            oidc_issuer="https://issuer.test",
            oidc_audience="api",
            oidc_human_clients=frozenset({"bff"}),
            bff_client_id="bff",
            bff_client_secret_file=str(secret),
            session_key_file=str(key),
            bff_redirect_uri="https://testserver/api/v1/auth/callback",
        )
    )


@pytest.mark.parametrize("kind", ["connection", "security"])
@pytest.mark.parametrize(
    "method,path",
    [
        ("GET", "/api/v1/auth/login"),
        ("GET", "/api/v1/auth/callback?state=synthetic&code=synthetic"),
        ("GET", "/api/v1/auth/session"),
        ("GET", "/api/v1/auth/context"),
        ("POST", "/api/v1/auth/logout"),
        ("GET", "/api/v1/system/status"),
    ],
)
def test_identity_persistence_failure_is_sanitized(
    app, monkeypatch, caplog, kind, method, path
):
    def unavailable(*args, **kwargs):
        if kind == "security":
            raise DatabaseSecurityError("synthetic-private-security-diagnostic")
        raise OperationalError(
            "synthetic-private-query",
            {},
            Exception("synthetic-private-connection-diagnostic"),
        )

    monkeypatch.setattr(app.state.engine, "connect", unavailable)
    with TestClient(
        app, base_url="https://testserver", raise_server_exceptions=False
    ) as http:
        assert http.get("/api/v1/health/live").status_code == 200
        assert http.get("/api/v1/health/ready").status_code == 503
        response = http.request(method, path)
    assert response.status_code == 503
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.headers["cache-control"] == "no-store"
    assert str(UUID(response.headers["X-Request-ID"])) == response.json()["request_id"]
    assert "set-cookie" not in response.headers
    assert "synthetic-private" not in response.text
    assert "synthetic-private" not in caplog.text


def test_provider_unavailability_uses_the_correlated_contract(client):
    from test_auth_http import signed
    from autosoc.security.oidc import ProviderUnavailable

    http, private, application = client

    def unavailable(*args):
        raise ProviderUnavailable("synthetic-private-provider")

    application.state.oidc_verifier._fetch = unavailable
    response = http.get(
        "/api/v1/auth/me", headers={"Authorization": "Bearer " + signed(private)}
    )
    assert response.status_code == 503
    assert response.json()["request_id"] == response.headers["X-Request-ID"]
    assert response.headers["cache-control"] == "no-store"
    assert "synthetic-private" not in response.text
