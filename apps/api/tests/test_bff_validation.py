"""Cryptographic ID token profile and secure configuration checks (simulated issuer)."""

import pytest

from autosoc.config import Settings
from autosoc.security.oidc import AuthenticationError
from autosoc.security.sessions import digest
from test_oidc import issuer as issuer, token


def test_valid_nonce_bound_id_token(issuer):
    private, verifier = issuer
    signed = token(private, typ="ID", aud="bff", azp="bff", nonce="expected")
    assert (
        verifier.verify_id_token(signed, "bff", digest("expected")) == "service-subject"
    )
    with pytest.raises(AuthenticationError):
        verifier.verify_access_token(signed)


@pytest.mark.parametrize(
    "changes",
    [
        {"nonce": "wrong"},
        {"nonce": None},
        {"typ": "Bearer"},
        {"aud": "other"},
        {"azp": "other"},
        {"exp": 1},
        {"iss": "https://other.test"},
        {"aud": ["bff", "other"], "azp": None},
    ],
)
def test_id_token_rejections(issuer, changes):
    private, verifier = issuer
    claims = dict(typ="ID", aud="bff", azp="bff", nonce="expected")
    claims.update(changes)
    with pytest.raises(AuthenticationError):
        verifier.verify_id_token(token(private, **claims), "bff", digest("expected"))


@pytest.mark.parametrize(
    "changes",
    [
        {"bff_redirect_uri": "http://localhost/api/v1/auth/callback"},
        {"bff_redirect_uri": "https://user:secret@local/api/v1/auth/callback"},
        {"bff_redirect_uri": "https://local/api/v1/auth/callback?next=other"},
        {"bff_client_id": "service"},
        {"session_idle_seconds": 900, "session_absolute_seconds": 60},
        {"session_absolute_seconds": 90000},
        {"session_key_file": None},
    ],
)
def test_bff_configuration_rejects_unsafe_values(changes):
    values = dict(
        environment="production",
        database_url="postgresql+psycopg://unused",
        oidc_issuer="https://issuer.test",
        oidc_audience="api",
        oidc_human_clients=frozenset({"bff"}),
        bff_client_id="bff",
        bff_redirect_uri="https://local/api/v1/auth/callback",
        bff_client_secret_file="/private/client",
        session_key_file="/private/key",
    )
    values.update(changes)
    with pytest.raises(ValueError):
        Settings(**values)


def test_id_token_access_hash_binding(issuer):
    import base64
    import hashlib

    private, verifier = issuer
    access = "provider-access-token"
    bound = (
        base64.urlsafe_b64encode(hashlib.sha256(access.encode()).digest()[:16])
        .rstrip(b"=")
        .decode()
    )
    signed = token(
        private, typ="ID", aud="bff", azp="bff", nonce="expected", at_hash=bound
    )
    assert verifier.verify_id_token(signed, "bff", digest("expected"), access)
    with pytest.raises(AuthenticationError):
        verifier.verify_id_token(signed, "bff", digest("expected"), "another-token")


@pytest.mark.parametrize(
    "path",
    [
        "//evil.example",
        "https://evil.example",
        "/foo?redirect=x",
        "/foo#bar",
        "/\\evil.example",
        "/%2f%2fevil.example",
    ],
)
def test_bff_success_path_rejects_external_or_ambiguous_urls(path):
    with pytest.raises(ValueError):
        Settings(
            environment="test",
            database_url="sqlite://",
            oidc_issuer="https://issuer.test",
            oidc_audience="api",
            bff_success_path=path,
        )
