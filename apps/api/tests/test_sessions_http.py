"""HTTP session lifecycle with simulated provider exchange and real PostgreSQL."""

import json
from datetime import timedelta
from urllib.parse import parse_qs, urlsplit
from uuid import UUID, uuid4

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from autosoc.config import Settings
from autosoc.main import create_app
from autosoc.persistence.identity_models import LoginAttempt, UserSession
from autosoc.persistence.models import AuditLog
from autosoc.security.internal import provision_user, revoke_sessions, disable_identity
from autosoc.security.oidc import (
    AuthenticationError,
    ProviderUnavailable,
    TokenIdentity,
)
from autosoc.security.routes import SESSION, CSRF
from autosoc.security.sessions import digest, utcnow
from test_postgres import db as db, pytestmark as pytestmark

IDENTITY = TokenIdentity("https://issuer.test", "human-sub", "bff", frozenset())


@pytest.fixture
def web(db, tmp_path):
    engine, org = db
    secret, key = tmp_path / "client-secret", tmp_path / "key"
    secret.write_text("x" * 48)
    key.write_bytes(Fernet.generate_key())
    settings = Settings(
        environment="test",
        database_url=engine.api_url.render_as_string(hide_password=False),
        oidc_issuer=IDENTITY.issuer,
        oidc_audience="api",
        oidc_human_clients=frozenset({"bff"}),
        oidc_service_clients=frozenset({"service"}),
        bff_client_id="bff",
        bff_client_secret_file=str(secret),
        session_key_file=str(key),
        bff_redirect_uri="https://testserver/api/v1/auth/callback",
    )
    app = create_app(settings)
    app.state.bff.authorize_url = lambda state, nonce, challenge: (
        "https://issuer.test/authorize?state="
        + state
        + "&nonce="
        + nonce
        + "&code_challenge="
        + challenge
    )
    app.state.bff.exchange = lambda *args: IDENTITY
    with Session(engine) as session, session.begin():
        uid = provision_user(
            session, IDENTITY, org, "SOC Analyst", frozenset({"bff"}), uuid4()
        )
    with TestClient(app, base_url="https://testserver") as http:
        yield http, app, engine, uid


def start(http):
    response = http.get("/api/v1/auth/login", follow_redirects=False)
    assert response.status_code == 302
    return parse_qs(urlsplit(response.headers["location"]).query)["state"][0]


def login(http):
    state = start(http)
    response = http.get(
        "/api/v1/auth/callback",
        params={"state": state, "code": "sample-code"},
        follow_redirects=False,
    )
    assert response.status_code == 303
    return response


def test_session_cookie_audit_and_logout(web, caplog):
    http, app, engine, uid = web
    response = login(http)
    cookies = response.headers.get_list("set-cookie")
    assert any(
        SESSION in c and "HttpOnly" in c and "Secure" in c and "SameSite=lax" in c
        for c in cookies
    )
    token = http.cookies.get(SESSION)
    response = http.get("/api/v1/auth/session")
    assert response.status_code == 200 and response.json()["identity_id"] == str(uid)
    assert response.headers["cache-control"] == "no-store"
    assert token not in response.text and "sample-code" not in response.text
    assert not any(
        k in response.json()
        for k in ("access_token", "refresh_token", "token", "session_id")
    )
    assert http.get("/api/v1/auth/context").json()["identity_type"] == "human"
    csrf = http.cookies.get(CSRF)
    response = http.post(
        "/api/v1/auth/logout",
        headers={"Origin": "https://testserver", "X-CSRF-Token": csrf},
    )
    assert response.status_code == 200
    correlation = UUID(response.headers["x-request-id"])
    assert http.get("/api/v1/auth/session").status_code == 401
    http.cookies.set(SESSION, token, domain="testserver.local", path="/")
    assert http.get("/api/v1/auth/session").status_code == 401
    with Session(engine) as session:
        row = session.scalar(select(UserSession))
        assert (
            row.token_hash == digest(token)
            and token != row.token_hash
            and row.revoked_at
        )
        event = session.scalar(
            select(AuditLog).where(AuditLog.action == "session.logout")
        )
        assert (
            event.actor_id == str(uid)
            and event.actor_type == "human"
            and event.correlation_id == correlation
        )
        assert all(value not in caplog.text for value in (token, csrf, "sample-code"))
        assert token not in str(
            [(a.actor_id, a.reason) for a in session.scalars(select(AuditLog))]
        )


@pytest.mark.parametrize(
    "reason", ["absolute", "idle", "revoked", "disabled", "missing"]
)
def test_session_rejected_after_state_change(web, reason):
    http, app, engine, uid = web
    login(http)
    if reason == "missing":
        http.cookies.clear()
    else:
        with Session(engine) as session, session.begin():
            row = session.scalar(select(UserSession))
            if reason == "absolute":
                row.expires_at = utcnow() - timedelta(seconds=1)
            elif reason == "idle":
                row.last_seen_at = utcnow() - timedelta(seconds=301)
            elif reason == "revoked":
                revoke_sessions(session, uid, uuid4(), row.id)
            else:
                disable_identity(session, uid, "human", uuid4())
    assert http.get("/api/v1/auth/session").status_code == 401


@pytest.mark.parametrize(
    "csrf,origin",
    [
        ("", "https://testserver"),
        ("wrong", "https://testserver"),
        ("correct", "https://attacker.test"),
        ("correct", ""),
    ],
)
def test_csrf_blocks_logout(web, csrf, origin):
    http, _, _, _ = web
    login(http)
    csrf = http.cookies.get(CSRF) if csrf == "correct" else csrf
    assert (
        http.post(
            "/api/v1/auth/logout", headers={"Origin": origin, "X-CSRF-Token": csrf}
        ).status_code
        == 403
    )
    assert http.get("/api/v1/auth/session").status_code == 200


@pytest.mark.parametrize(
    "mode",
    [
        "wrong-state",
        "missing-cookie",
        "expired-attempt",
        "replay",
        "invalid-code",
        "unknown",
        "disabled",
        "service",
        "provider-down",
    ],
)
def test_callback_denials(web, mode):
    http, app, engine, uid = web
    state = start(http)
    if mode == "wrong-state":
        state = "different"
    elif mode == "missing-cookie":
        http.cookies.clear()
    elif mode == "expired-attempt":
        with Session(engine) as session, session.begin():
            session.get(LoginAttempt, digest(state)).expires_at = utcnow() - timedelta(
                seconds=1
            )
    elif mode == "replay":
        assert (
            http.get(
                "/api/v1/auth/callback",
                params={"state": state, "code": "first"},
                follow_redirects=False,
            ).status_code
            == 303
        )
    elif mode == "invalid-code":

        def rejected(*args):
            raise AuthenticationError("sensitive code")

        app.state.bff.exchange = rejected
    elif mode == "provider-down":

        def unavailable(*args):
            raise ProviderUnavailable("internal details")

        app.state.bff.exchange = unavailable
    elif mode == "unknown":
        app.state.bff.exchange = lambda *args: TokenIdentity(
            IDENTITY.issuer, "other", "bff", frozenset()
        )
    elif mode == "service":
        app.state.bff.exchange = lambda *args: TokenIdentity(
            IDENTITY.issuer, "service", "service", frozenset()
        )
    else:
        with Session(engine) as session, session.begin():
            disable_identity(session, uid, "human", uuid4())
    response = http.get(
        "/api/v1/auth/callback",
        params={"state": state, "code": "sample-code"},
        follow_redirects=False,
    )
    assert response.status_code == (503 if mode == "provider-down" else 401)
    assert "sample-code" not in response.text and "internal" not in response.text
    with Session(engine) as session:
        assert (
            session.scalar(
                select(AuditLog).where(AuditLog.action == "login.denied")
            ).result
            == "denied"
        )


def test_rotation_and_revoke_all(web):
    http, _, engine, uid = web
    login(http)
    old = http.cookies.get(SESSION)
    login(http)
    assert old != http.cookies.get(SESSION)
    with Session(engine) as session, session.begin():
        assert session.get(UserSession, digest(old)).revoked_at
        assert revoke_sessions(session, uid, uuid4()) == 1
    assert http.get("/api/v1/auth/session").status_code == 401


def test_callback_browser_binding_and_attempt_confidentiality(web):
    http, app, engine, uid = web
    state = start(http)
    with Session(engine) as session:
        attempt = session.get(LoginAttempt, digest(state))
        assert state not in attempt.verifier_ciphertext
        assert len(attempt.nonce_hash) == 64 and len(attempt.binding_hash) == 64
    # An unrelated browser knowing the URL state cannot consume the attempt.
    with TestClient(app, base_url="https://testserver") as other:
        assert (
            other.get(
                "/api/v1/auth/callback", params={"state": state, "code": "sample-code"}
            ).status_code
            == 401
        )
    assert (
        http.get(
            "/api/v1/auth/callback",
            params={"state": state, "code": "sample-code"},
            follow_redirects=False,
        ).status_code
        == 303
    )


def test_internal_dependency_verifies_service_and_local_state(web):
    import time
    import jwt
    from cryptography.hazmat.primitives.asymmetric import rsa
    from autosoc.security.internal import provision_service

    http, app, engine, uid = web
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(private.public_key()))
    public.update(kid="service-key", use="sig", alg="RS256")
    app.state.oidc_verifier._fetch = lambda url: (
        {"issuer": IDENTITY.issuer, "jwks_uri": IDENTITY.issuer + "/keys"}
        if url.endswith("openid-configuration")
        else {"keys": [public]}
    )
    claims = dict(
        iss=IDENTITY.issuer,
        sub="service-subject",
        azp="service",
        typ="Bearer",
        aud="api",
        exp=int(time.time()) + 60,
        iat=int(time.time()),
    )
    token = jwt.encode(
        claims, private, algorithm="RS256", headers={"kid": "service-key"}
    )
    headers = {"Authorization": "Bearer " + token}
    assert http.get("/api/v1/auth/context", headers=headers).status_code == 401
    with Session(engine) as db, db.begin():
        from autosoc.persistence.models import Membership

        org = db.scalar(
            select(Membership.organization_id).where(Membership.user_id == uid)
        )
        sid = provision_service(
            db,
            TokenIdentity(IDENTITY.issuer, "service-subject", "service", frozenset()),
            org,
            {"alerts:ingest"},
            frozenset({"service"}),
            uuid4(),
        )
    response = http.get("/api/v1/auth/context", headers=headers)
    assert response.status_code == 200 and response.json()["organization_id"] == str(
        org
    )
    assert response.json()["role"] is None and response.json()["permissions"] == [
        "alerts:ingest"
    ]
    assert http.get("/api/v1/auth/session", headers=headers).status_code == 401
    with Session(engine) as db, db.begin():
        disable_identity(db, sid, "service", uuid4())
    assert http.get("/api/v1/auth/context", headers=headers).status_code == 401


def test_membership_change_is_read_and_ambiguous_scope_rejected(web):
    from autosoc.persistence.models import Membership

    http, _, engine, uid = web
    login(http)
    with Session(engine) as db, db.begin():
        # Change the role to prove the current context is not a cached JWT claim.
        member = db.scalar(select(Membership).where(Membership.user_id == uid))
        member.role = "Auditor"
    assert http.get("/api/v1/auth/context").json()["role"] == "Auditor"
    with Session(engine) as db, db.begin():
        # Preserve the session FK while removing the unique operational scope.
        from autosoc.persistence.models import Organization

        other = uuid4()
        db.add(Organization(id=other, name="additional"))
        db.flush()
        db.add(Membership(user_id=uid, organization_id=other, role="Auditor"))
    assert http.get("/api/v1/auth/context").status_code == 401
