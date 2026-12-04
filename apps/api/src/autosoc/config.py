"""Validated application configuration."""
from urllib.parse import urlsplit

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="AUTOSOC_", extra="ignore", hide_input_in_errors=True)
    environment: str = Field(default="development", pattern="^(development|test|production)$")
    database_url: str = Field(repr=False)
    oidc_issuer: str
    oidc_audience: str
    oidc_ca_file: str | None = None
    oidc_human_clients: frozenset[str] = frozenset()
    oidc_service_clients: frozenset[str] = frozenset()
    bff_client_id: str | None = None
    bff_client_secret_file: str | None = None
    bff_redirect_uri: str | None = None
    session_key_file: str | None = None
    pagination_key_file: str | None = None
    session_absolute_seconds: int = Field(default=900, ge=60, le=3600)
    session_idle_seconds: int = Field(default=300, ge=30, le=900)
    ai_enabled: bool = False

    @model_validator(mode="after")
    def validate_identity(self):
        issuer = urlsplit(self.oidc_issuer)
        if issuer.username or issuer.password or issuer.query or issuer.fragment or not issuer.hostname:
            raise ValueError("invalid OIDC issuer")
        if self.oidc_human_clients & self.oidc_service_clients:
            raise ValueError("human and service clients must be disjoint")
        clients = self.oidc_human_clients | self.oidc_service_clients
        if any(not client or len(client) > 255 for client in clients):
            raise ValueError("invalid OIDC client identifier")
        if clients and (issuer.scheme != "https" or not self.oidc_audience):
            raise ValueError("configured authentication requires HTTPS and an audience")
        if self.environment == "production" and (issuer.scheme != "https" or not clients):
            raise ValueError("production requires HTTPS and configured OIDC clients")
        bff = (self.bff_client_id, self.bff_client_secret_file, self.bff_redirect_uri, self.session_key_file)
        if any(bff):
            if not all(bff) or self.bff_client_id not in self.oidc_human_clients:
                raise ValueError("BFF requires a configured human client, secret, key and callback")
            callback = urlsplit(self.bff_redirect_uri)
            if (callback.scheme != "https" or not callback.hostname or callback.username
                    or callback.password or callback.query or callback.fragment
                    or callback.path != "/api/v1/auth/callback"):
                raise ValueError("BFF requires a fixed HTTPS callback")
            if self.session_idle_seconds > self.session_absolute_seconds:
                raise ValueError("idle expiry must not exceed absolute expiry")
        return self
