import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

from autosoc.security.oidc import AuthenticationError, OIDCVerifier

ISSUER = "https://identity.example.test/realms/lab"


@pytest.fixture
def issuer():
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    import json

    public = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(private.public_key()))
    public.update({"kid": "key1", "use": "sig", "alg": "RS256"})
    verifier = OIDCVerifier(ISSUER, "autosoc", allowed_clients=frozenset({"service"}))
    verifier._fetch = lambda url: (
        {"issuer": ISSUER, "jwks_uri": "https://identity.example.test/jwks"}
        if url.endswith("openid-configuration")
        else {"keys": [public]}
    )
    return private, verifier


def token(private, **overrides):
    claims = {
        "iss": ISSUER,
        "sub": "service-subject",
        "aud": "autosoc",
        "exp": int(time.time()) + 60,
        "iat": int(time.time()),
        "typ": "Bearer",
        "azp": "service",
        "scope": "events:ingest",
    }
    claims.update(overrides)
    return jwt.encode(claims, private, algorithm="RS256", headers={"kid": "key1"})


def test_valid_access_token(issuer):
    private, verifier = issuer
    assert verifier.verify_access_token(token(private)).scopes == frozenset(
        {"events:ingest"}
    )


@pytest.mark.parametrize(
    "override",
    [
        {"exp": 1},
        {"iss": "https://wrong"},
        {"aud": "wrong"},
        {"typ": "ID"},
        {"azp": "unapproved"},
    ],
)
def test_invalid_claims_are_rejected(issuer, override):
    private, verifier = issuer
    with pytest.raises(AuthenticationError):
        verifier.verify_access_token(token(private, **override))


def test_signature_is_checked(issuer):
    _, verifier = issuer
    other = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    with pytest.raises(AuthenticationError):
        verifier.verify_access_token(token(other))


def test_unapproved_algorithm_is_rejected(issuer):
    _, verifier = issuer
    signed = jwt.encode(
        {"sub": "someone"},
        "0123456789abcdef0123456789abcdef",
        algorithm="HS256",
        headers={"kid": "key1"},
    )
    with pytest.raises(AuthenticationError):
        verifier.verify_access_token(signed)


def test_unknown_key_refreshes_after_rotation(issuer):
    import json

    private, verifier = issuer
    verifier.verify_access_token(token(private))
    rotated = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(rotated.public_key()))
    public.update({"kid": "key2", "use": "sig", "alg": "RS256"})
    verifier._fetch = lambda url: (
        {"issuer": ISSUER, "jwks_uri": "https://identity.example.test/jwks"}
        if url.endswith("openid-configuration")
        else {"keys": [public]}
    )
    verifier._last_refresh -= 6
    claims = {
        "iss": ISSUER,
        "sub": "service-subject",
        "aud": "autosoc",
        "exp": int(time.time()) + 60,
        "iat": int(time.time()),
        "typ": "Bearer",
        "azp": "service",
    }
    signed = jwt.encode(claims, rotated, algorithm="RS256", headers={"kid": "key2"})
    assert verifier.verify_access_token(signed).subject == "service-subject"
