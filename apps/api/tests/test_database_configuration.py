"""Credential loading is independent per process and production rejects plaintext transport."""

import secrets

import pytest
from sqlalchemy.engine import make_url

from autosoc.config import Settings
from autosoc.database import load_url


def database_url():
    return (
        make_url("postgresql+psycopg://autosoc_f01_api@127.0.0.1:55433/autosoc_f01")
        .set(password=secrets.token_urlsafe(24))
        .render_as_string(hide_password=False)
    )


def test_explicit_private_file_and_repr(tmp_path, monkeypatch):
    monkeypatch.delenv("AUTOSOC_DATABASE_URL", raising=False)
    monkeypatch.delenv("AUTOSOC_DATABASE_URL_FILE", raising=False)
    path = tmp_path / "api.url"
    url = database_url()
    path.write_text(url)
    path.chmod(0o600)
    settings = Settings(
        environment="test",
        database_url_file=str(path),
        oidc_issuer="https://issuer.example.test",
        oidc_audience="api",
    )
    assert settings.database_url == url
    assert make_url(url).password not in repr(settings)


def test_publicly_readable_secret_rejected(tmp_path):
    path = tmp_path / "worker.url"
    path.write_text(database_url())
    path.chmod(0o644)
    with pytest.raises(ValueError, match="private"):
        load_url("worker", path=str(path))


def test_ambiguous_sources_rejected(tmp_path):
    path = tmp_path / "api.url"
    path.write_text(database_url())
    path.chmod(0o600)
    with pytest.raises(ValueError, match="exactly one"):
        load_url("api", value=database_url(), path=str(path))


@pytest.mark.parametrize("kind", ["worker", "bootstrap", "migrator"])
def test_other_process_never_falls_back_to_api(kind, monkeypatch):
    from autosoc.database import VARIABLES

    monkeypatch.delenv(VARIABLES[kind], raising=False)
    monkeypatch.delenv(VARIABLES[kind] + "_FILE", raising=False)
    monkeypatch.setenv("AUTOSOC_DATABASE_URL", database_url())
    with pytest.raises(ValueError, match="process-specific"):
        load_url(kind)


def test_production_requires_verified_database_tls():
    with pytest.raises(ValueError, match="TLS verification"):
        Settings(
            environment="production",
            database_url=database_url(),
            oidc_issuer="https://issuer.example.test",
            oidc_audience="api",
            oidc_human_clients=frozenset({"human"}),
        )


@pytest.mark.parametrize("kind", ["api", "worker", "bootstrap", "migrator"])
def test_production_tls_applies_to_every_process(kind, monkeypatch):
    monkeypatch.setenv("AUTOSOC_ENVIRONMENT", "production")
    value = database_url()
    with pytest.raises(ValueError, match="TLS verification"):
        load_url(kind, value=value)
    verified = (
        make_url(value)
        .update_query_dict({"sslmode": "verify-full"})
        .render_as_string(hide_password=False)
    )
    assert load_url(kind, value=verified) == verified
