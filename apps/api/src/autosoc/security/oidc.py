"""OIDC discovery and access token verification.

The issuer is a configured trust anchor. Token-provided key URLs are never used.
"""

import base64
import hashlib
import secrets
import json
import ssl
import threading
import time
from dataclasses import dataclass
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, HTTPSHandler, Request, build_opener

import jwt


class AuthenticationError(Exception):
    pass


class ProviderUnavailable(Exception):
    pass


class NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


@dataclass(frozen=True)
class TokenIdentity:
    issuer: str
    subject: str
    client_id: str
    scopes: frozenset[str]


class OIDCVerifier:
    def __init__(
        self,
        issuer: str,
        audience: str,
        *,
        ca_file: str | None = None,
        allowed_clients: frozenset[str],
        timeout: float = 5,
        cache_seconds: int = 300,
    ):
        parsed = urlsplit(issuer)
        if (
            parsed.scheme != "https"
            or not parsed.netloc
            or parsed.query
            or parsed.fragment
            or parsed.username
        ):
            raise ValueError("issuer must be a configured HTTPS URL")
        if not audience or not allowed_clients:
            raise ValueError("audience and permitted clients are required")
        self.issuer = issuer.rstrip("/")
        self.audience = audience
        self.allowed_clients = allowed_clients
        self.timeout = timeout
        self.cache_seconds = cache_seconds
        self.opener = build_opener(
            NoRedirects(),
            HTTPSHandler(context=ssl.create_default_context(cafile=ca_file)),
        )
        self._keys = {}
        self._expires = 0.0
        self._last_refresh = 0.0
        self._lock = threading.Lock()
        self._retry_after = 0.0

    def _fetch(self, url: str) -> dict:
        try:
            with self.opener.open(
                Request(url, headers={"Accept": "application/json"}),
                timeout=self.timeout,
            ) as response:
                data = response.read(1024 * 1024 + 1)
                if len(data) > 1024 * 1024:
                    raise ProviderUnavailable("OIDC response too large")
                result = json.loads(data)
                if not isinstance(result, dict):
                    raise ValueError("invalid JSON object")
                return result
        except (HTTPError, URLError, OSError, ValueError) as error:
            raise ProviderUnavailable("OIDC provider unavailable") from error

    def _refresh(self) -> None:
        metadata = self._fetch(self.issuer + "/.well-known/openid-configuration")
        if metadata.get("issuer") != self.issuer:
            raise ProviderUnavailable("OIDC discovery issuer mismatch")
        jwks_uri = metadata.get("jwks_uri", "")
        if not isinstance(jwks_uri, str):
            raise ProviderUnavailable("OIDC JWKS endpoint invalid")
        issuer_url, keys_url = urlsplit(self.issuer), urlsplit(jwks_uri)
        if (
            keys_url.scheme != "https"
            or keys_url.netloc != issuer_url.netloc
            or keys_url.username
            or keys_url.fragment
            or keys_url.query
        ):
            raise ProviderUnavailable("OIDC JWKS endpoint invalid")
        keys = self._fetch(jwks_uri).get("keys")
        if not isinstance(keys, list):
            raise ProviderUnavailable("OIDC JWKS invalid")
        usable = {}
        for item in keys:
            if not isinstance(item, dict):
                raise ProviderUnavailable("OIDC JWKS invalid")
            if (
                item.get("kty") == "RSA"
                and item.get("use", "sig") == "sig"
                and item.get("alg", "RS256") == "RS256"
            ):
                kid = item.get("kid")
                if isinstance(kid, str) and kid:
                    if kid in usable:
                        raise ProviderUnavailable("OIDC JWKS contains ambiguous keys")
                    try:
                        key = jwt.PyJWK.from_dict(item, algorithm="RS256").key
                        if key.key_size < 2048:
                            continue
                        if "key_ops" in item and "verify" not in item["key_ops"]:
                            continue
                        usable[kid] = key
                    except (TypeError, ValueError, jwt.PyJWTError):
                        continue
        if not usable:
            raise ProviderUnavailable("OIDC JWKS contains no usable keys")
        self._keys = usable
        self._last_refresh = time.monotonic()
        self._expires = self._last_refresh + self.cache_seconds

    def _decode(self, token: str, audience: str) -> dict:
        if len(token) > 16384:
            raise AuthenticationError("invalid token")
        try:
            header = jwt.get_unverified_header(token)
            kid = header.get("kid")
            if header.get("alg") != "RS256" or not isinstance(kid, str) or not kid:
                raise AuthenticationError("invalid token")
            with self._lock:
                now = time.monotonic()
                if now >= self._expires or (
                    kid not in self._keys and now - self._last_refresh >= 5
                ):
                    if now < self._retry_after:
                        raise ProviderUnavailable("OIDC provider unavailable")
                    try:
                        self._refresh()
                    except ProviderUnavailable:
                        self._retry_after = time.monotonic() + 5
                        raise
                key = self._keys.get(kid)
            if key is None:
                raise AuthenticationError("invalid token")
            claims = jwt.decode(
                token,
                key=key,
                algorithms=["RS256"],
                issuer=self.issuer,
                audience=audience,
                options={"require": ["exp", "iat", "iss", "aud", "sub"]},
            )
            return claims
        except jwt.PyJWTError as error:
            raise AuthenticationError("invalid token") from error

    def verify_access_token(self, token: str) -> TokenIdentity:
        claims = self._decode(token, self.audience)
        client_id = claims.get("azp")
        if (
            claims.get("typ") != "Bearer"
            or not isinstance(client_id, str)
            or client_id not in self.allowed_clients
        ):
            raise AuthenticationError("invalid token")
        subject = claims["sub"]
        if not isinstance(subject, str) or not subject or len(subject) > 255:
            raise AuthenticationError("invalid token")
        scope = claims.get("scope", "")
        if not isinstance(scope, str):
            raise AuthenticationError("invalid token")
        return TokenIdentity(self.issuer, subject, client_id, frozenset(scope.split()))

    def verify_id_token(
        self,
        token: str,
        client_id: str,
        nonce_hash: str,
        access_token: str | None = None,
    ) -> str:
        claims = self._decode(token, client_id)
        nonce, subject = claims.get("nonce"), claims.get("sub")
        aud = claims.get("aud")
        if (
            claims.get("typ") != "ID"
            or claims.get("azp", client_id) != client_id
            or (
                isinstance(aud, list)
                and len(aud) > 1
                and claims.get("azp") != client_id
            )
            or not isinstance(nonce, str)
            or not secrets.compare_digest(
                hashlib.sha256(nonce.encode()).hexdigest(), nonce_hash
            )
            or not isinstance(subject, str)
            or not subject
            or len(subject) > 255
        ):
            raise AuthenticationError("invalid ID token")
        if "at_hash" in claims:
            if access_token is None or not isinstance(claims["at_hash"], str):
                raise AuthenticationError("invalid token binding")
            expected = (
                base64.urlsafe_b64encode(
                    hashlib.sha256(access_token.encode()).digest()[:16]
                )
                .rstrip(b"=")
                .decode()
            )
            if not secrets.compare_digest(expected, claims["at_hash"]):
                raise AuthenticationError("invalid token binding")
        return subject
