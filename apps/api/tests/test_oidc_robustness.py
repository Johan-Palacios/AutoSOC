import pytest

from autosoc.security.oidc import OIDCVerifier, ProviderUnavailable

ISSUER = "https://issuer.example.test/realm"


@pytest.mark.parametrize(
    "metadata",
    [
        {
            "issuer": "https://wrong.test",
            "jwks_uri": "https://issuer.example.test/jwks",
        },
        {"issuer": ISSUER, "jwks_uri": "https://other.test/jwks"},
        {"issuer": ISSUER, "jwks_uri": ["https://issuer.example.test/jwks"]},
    ],
)
def test_discovery_is_a_trust_boundary(metadata):
    verifier = OIDCVerifier(ISSUER, "api", allowed_clients=frozenset({"service"}))
    verifier._fetch = lambda _: metadata
    with pytest.raises(ProviderUnavailable):
        verifier._refresh()


def test_malformed_jwks_rejected():
    verifier = OIDCVerifier(ISSUER, "api", allowed_clients=frozenset({"service"}))
    verifier._fetch = lambda url: (
        {"issuer": ISSUER, "jwks_uri": "https://issuer.example.test/jwks"}
        if url.endswith("openid-configuration")
        else {"keys": ["invalid"]}
    )
    with pytest.raises(ProviderUnavailable):
        verifier._refresh()
