"""Authorization Code + PKCE transport, with provider tokens kept in memory."""

import json
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request

from .oidc import AuthenticationError, ProviderUnavailable


class BFFClient:
    def __init__(self, settings, verifier):
        self.settings = settings
        self.verifier = verifier
        self.client_id = settings.bff_client_id
        self.secret = Path(settings.bff_client_secret_file).read_text().strip()
        if len(self.secret) < 32:
            raise ValueError("BFF client secret must be provisioned securely")

    def endpoint(self, name):
        metadata = self.verifier._fetch(
            self.verifier.issuer + "/.well-known/openid-configuration"
        )
        if metadata.get("issuer") != self.verifier.issuer:
            raise ProviderUnavailable("invalid provider metadata")
        value = metadata.get(name, "")
        if not isinstance(value, str):
            raise ProviderUnavailable("invalid provider endpoint")
        issuer, target = urlsplit(self.verifier.issuer), urlsplit(value)
        if (
            target.scheme != "https"
            or target.netloc != issuer.netloc
            or target.username
            or target.query
            or target.fragment
        ):
            raise ProviderUnavailable("invalid provider endpoint")
        return value

    def authorize_url(self, state, nonce, challenge):
        return (
            self.endpoint("authorization_endpoint")
            + "?"
            + urlencode(
                {
                    "client_id": self.client_id,
                    "response_type": "code",
                    "scope": "openid",
                    "redirect_uri": self.settings.bff_redirect_uri,
                    "state": state,
                    "nonce": nonce,
                    "code_challenge": challenge,
                    "code_challenge_method": "S256",
                }
            )
        )

    def exchange(self, code, verifier, nonce_hash):
        body = urlencode(
            {
                "grant_type": "authorization_code",
                "client_id": self.client_id,
                "client_secret": self.secret,
                "redirect_uri": self.settings.bff_redirect_uri,
                "code": code,
                "code_verifier": verifier,
            }
        ).encode()
        req = Request(
            self.endpoint("token_endpoint"),
            data=body,
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "Accept": "application/json",
            },
        )
        try:
            with self.verifier.opener.open(
                req, timeout=self.verifier.timeout
            ) as response:
                raw = response.read(65537)
                if len(raw) > 65536:
                    raise ProviderUnavailable("provider response too large")
                tokens = json.loads(raw)
        except HTTPError as error:
            if error.code in (400, 401):
                raise AuthenticationError("code exchange rejected") from None
            raise ProviderUnavailable("provider unavailable") from None
        except (URLError, OSError, ValueError):
            raise ProviderUnavailable("provider unavailable") from None
        if not isinstance(tokens, dict):
            raise AuthenticationError("invalid token response")
        access, id_token = tokens.get("access_token"), tokens.get("id_token")
        if not isinstance(access, str) or not isinstance(id_token, str):
            raise AuthenticationError("invalid token response")
        identity = self.verifier.verify_access_token(access)
        subject = self.verifier.verify_id_token(
            id_token, self.client_id, nonce_hash, access
        )
        if identity.client_id != self.client_id or subject != identity.subject:
            raise AuthenticationError("token identity mismatch")
        # Access/ID/refresh tokens are intentionally neither persisted nor returned.
        return identity
