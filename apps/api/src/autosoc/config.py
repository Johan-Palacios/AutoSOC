"""Validated application configuration."""

from urllib.parse import urlsplit

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="AUTOSOC_", extra="ignore", hide_input_in_errors=True
    )
    environment: str = Field(
        default="development", pattern="^(development|test|production)$"
    )
    database_url: str = Field(default="", repr=False)
    database_url_file: str | None = Field(default=None, repr=False)
    oidc_issuer: str
    oidc_audience: str
    oidc_ca_file: str | None = None
    oidc_human_clients: frozenset[str] = frozenset()
    oidc_service_clients: frozenset[str] = frozenset()
    bff_client_id: str | None = None
    bff_client_secret_file: str | None = None
    bff_redirect_uri: str | None = None
    bff_success_path: str = "/api/v1/auth/session"
    dashboard_directory: str | None = None
    enable_api_docs: bool = False
    session_key_file: str | None = None
    pagination_key_file: str | None = None
    session_absolute_seconds: int = Field(default=900, ge=60, le=3600)
    session_idle_seconds: int = Field(default=300, ge=30, le=900)
    ingest_max_bytes: int = Field(default=65536, ge=1024, le=1048576)
    ingest_rate_per_second: float = Field(default=100, gt=0, le=1000)
    ingest_burst: int = Field(default=200, ge=1, le=2000)
    ai_enabled: bool = False

    @model_validator(mode="after")
    def validate_identity(self):
        from .database import load_url
        from sqlalchemy.engine import make_url

        if (
            not self.bff_success_path.startswith("/")
            or self.bff_success_path.startswith("//")
            or "?" in self.bff_success_path
            or "#" in self.bff_success_path
            or "%" in self.bff_success_path
            or "\\" in self.bff_success_path
            or any(ord(c) < 32 for c in self.bff_success_path)
        ):
            raise ValueError("BFF success path must be a fixed local path")
        if self.environment == "production" and self.enable_api_docs:
            raise ValueError("API documentation must be disabled in production")
        if self.database_url_file and self.database_url:
            raise ValueError("configure exactly one API database credential source")
        if not self.database_url:
            self.database_url = load_url("api", path=self.database_url_file)
        if self.environment == "production":
            parsed_db = make_url(self.database_url)
            if (
                parsed_db.get_backend_name() != "postgresql"
                or parsed_db.query.get("sslmode") != "verify-full"
            ):
                raise ValueError(
                    "production requires PostgreSQL with full TLS verification"
                )
        issuer = urlsplit(self.oidc_issuer)
        if (
            issuer.username
            or issuer.password
            or issuer.query
            or issuer.fragment
            or not issuer.hostname
        ):
            raise ValueError("invalid OIDC issuer")
        if self.oidc_human_clients & self.oidc_service_clients:
            raise ValueError("human and service clients must be disjoint")
        clients = self.oidc_human_clients | self.oidc_service_clients
        if any(not client or len(client) > 255 for client in clients):
            raise ValueError("invalid OIDC client identifier")
        if clients and (issuer.scheme != "https" or not self.oidc_audience):
            raise ValueError("configured authentication requires HTTPS and an audience")
        if self.environment == "production" and (
            issuer.scheme != "https" or not clients
        ):
            raise ValueError("production requires HTTPS and configured OIDC clients")
        bff = (
            self.bff_client_id,
            self.bff_client_secret_file,
            self.bff_redirect_uri,
            self.session_key_file,
        )
        if any(bff):
            if not all(bff) or self.bff_client_id not in self.oidc_human_clients:
                raise ValueError(
                    "BFF requires a configured human client, secret, key and callback"
                )
            callback = urlsplit(self.bff_redirect_uri)
            if (
                callback.scheme != "https"
                or not callback.hostname
                or callback.username
                or callback.password
                or callback.query
                or callback.fragment
                or callback.path != "/api/v1/auth/callback"
            ):
                raise ValueError("BFF requires a fixed HTTPS callback")
            if self.session_idle_seconds > self.session_absolute_seconds:
                raise ValueError("idle expiry must not exceed absolute expiry")
        return self


class BootstrapSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="AUTOSOC_", extra="ignore", hide_input_in_errors=True
    )
    oidc_issuer: str
    oidc_audience: str
    oidc_ca_file: str | None = None
    oidc_human_clients: frozenset[str] = frozenset()
    oidc_service_clients: frozenset[str] = frozenset()

    @model_validator(mode="after")
    def disjoint_clients(self):
        if self.oidc_human_clients & self.oidc_service_clients:
            raise ValueError("human and service clients must be disjoint")
        return self
