import json
import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from autosoc.config import Settings
from autosoc.main import create_app
from autosoc.security.oidc import ProviderUnavailable


@pytest.fixture
def client():
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(private.public_key()))
    public.update({"kid": "http-key", "use": "sig", "alg": "RS256"})
    app = create_app(
        Settings(
            environment="test",
            database_url="sqlite://",
            oidc_issuer="https://issuer.example.test/realm",
            oidc_audience="autosoc-api",
            oidc_human_clients=frozenset({"human"}),
            oidc_service_clients=frozenset({"service"}),
        )
    )
    app.state.oidc_verifier._fetch = lambda url: (
        {
            "issuer": "https://issuer.example.test/realm",
            "jwks_uri": "https://issuer.example.test/jwks",
        }
        if url.endswith("openid-configuration")
        else {"keys": [public]}
    )
    with TestClient(app) as http:
        yield http, private, app


def signed(private, **changes):
    claims = {
        "iss": "https://issuer.example.test/realm",
        "sub": "verified-subject",
        "aud": "autosoc-api",
        "iat": int(time.time()),
        "exp": int(time.time()) + 60,
        "typ": "Bearer",
        "azp": "service",
    }
    claims.update(changes)
    return jwt.encode(claims, private, algorithm="RS256", headers={"kid": "http-key"})


@pytest.mark.parametrize("client_id,kind", [("human", "human"), ("service", "service")])
def test_http_valid_identity(client, client_id, kind):
    http, private, _ = client
    token = signed(private, azp=client_id)
    response = http.get("/api/v1/auth/me", headers={"Authorization": "Bearer " + token})
    assert response.status_code == 200
    assert response.json() == {
        "authenticated": True,
        "subject": "verified-subject",
        "issuer": "https://issuer.example.test/realm",
        "identity_type": kind,
    }
    assert token not in response.text
    assert "Bearer" in json.dumps(
        http.get("/openapi.json").json()["components"]["securitySchemes"]
    )


@pytest.mark.parametrize(
    "changes",
    [
        {"exp": 1},
        {"iss": "https://wrong.test"},
        {"aud": "wrong"},
        {"typ": "ID"},
        {"azp": "unapproved"},
        {"nbf": int(time.time()) + 3600},
        {"azp": ["service"]},
    ],
)
def test_http_invalid_claims(client, changes):
    http, private, _ = client
    token = signed(private, **changes)
    response = http.get("/api/v1/auth/me", headers={"Authorization": "Bearer " + token})
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    assert token not in response.text


@pytest.mark.parametrize(
    "authorization", [None, "Bearer bad", "Basic anything", "Bearer"]
)
def test_http_unauthenticated(client, authorization):
    http, _, _ = client
    headers = {"Authorization": authorization} if authorization else {}
    response = http.get("/api/v1/auth/me", headers=headers)
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_http_signature_and_algorithm(client):
    http, _, _ = client
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    invalid_signature = signed(private)
    hmac = jwt.encode(
        {"sub": "unverified"},
        "0123456789abcdef0123456789abcdef",
        algorithm="HS256",
        headers={"kid": "http-key"},
    )
    for token in (invalid_signature, hmac):
        assert (
            http.get(
                "/api/v1/auth/me", headers={"Authorization": "Bearer " + token}
            ).status_code
            == 401
        )


def test_http_provider_failure(client):
    http, private, app = client

    def unavailable(url):
        raise ProviderUnavailable("secret provider diagnostic")

    app.state.oidc_verifier._fetch = unavailable
    token = signed(private)
    response = http.get("/api/v1/auth/me", headers={"Authorization": "Bearer " + token})
    assert response.status_code == 503
    assert "secret" not in response.text
    assert token not in response.text


def test_production_rejects_missing_and_overlapping_clients():
    with pytest.raises(ValueError):
        Settings(
            environment="production",
            database_url="sqlite://",
            oidc_issuer="https://issuer.test",
            oidc_audience="a",
        )
    with pytest.raises(ValueError):
        Settings(
            database_url="sqlite://",
            oidc_issuer="https://issuer.test",
            oidc_audience="a",
            oidc_human_clients=frozenset({"same"}),
            oidc_service_clients=frozenset({"same"}),
        )
