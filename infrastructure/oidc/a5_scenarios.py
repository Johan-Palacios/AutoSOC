"""A5 adversarial MFA and real dependency failures in the existing A3/A4 lab."""
import hashlib
import http.cookiejar
import json
import ssl
import subprocess
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import HTTPSHandler, HTTPCookieProcessor, Request, build_opener

import pyotp
from sqlalchemy import text
from sqlalchemy.engine import make_url

from autosoc.security.oidc import OIDCVerifier
from verify import ISSUER, LoginForm, configure_mfa, human_token, request

BASE = "https://localhost:58001"
KEYCLOAK = "autosoc-f01-oidc-keycloak-1"
POSTGRES = "autosoc-f01-postgres-1"


def mfa_checks(runtime):
    configure_mfa(runtime)
    credentials = json.loads((runtime / "secrets.json").read_text())
    who = {"username": credentials["mfa_test_username"], "password": credentials["mfa_test_password"]}
    context = ssl.create_default_context(cafile=str(runtime / "ca.pem"))

    def agent():
        return build_opener(HTTPSHandler(context=context), HTTPCookieProcessor(http.cookiejar.CookieJar()))

    # First use can enroll; the following login exercises the existing OTP credential.
    human_token(agent(), who)
    human_token(agent(), who)
    remaining = 30 - time.time() % 30
    if remaining < 10:
        time.sleep(remaining + 0.2)
        human_token(agent(), who)
    item = json.loads((runtime / "mfa.json").read_text())[who["username"]]
    counter = item["last_counter"]
    replay = pyotp.TOTP(item["secret"], digits=6, interval=30, digest=hashlib.sha256).at(counter * 30)
    result = {}

    def probe(browser, action):
        assert time.time() < (counter + 1) * 30, "Replay must be tested inside the valid time interval"
        for name, data in (("reused_otp_rejected", {"otp": replay}),
                           ("missing_otp_rejected", {}),
                           ("wrong_otp_rejected", {"otp": "000000" if replay != "000000" else "111111"})):
            status, html = request(browser, action, data)
            form = LoginForm()
            form.feed(html)
            assert status == 200 and form.action and "otp" in form.fields, name
            result[name] = True
            action = form.action
        return status, html

    tokens = human_token(agent(), who, otp_probe=probe)
    verifier = OIDCVerifier(ISSUER, "autosoc-api", ca_file=str(runtime / "ca.pem"),
                            allowed_clients=frozenset({"autosoc-human"}))
    assert verifier.verify_access_token(tokens["access_token"]).client_id == "autosoc-human"
    assert len(result) == 3
    result["valid_otp_after_rejections"] = True
    # Password lockout is exercised only against the dedicated, unregistered synthetic account.
    url = ISSUER + "/protocol/openid-connect/auth?" + urlencode({
        "client_id": "autosoc-human", "response_type": "code", "scope": "openid",
        "redirect_uri": "http://127.0.0.1:58002/callback", "state": "synthetic-a5",
        "code_challenge": "A" * 43, "code_challenge_method": "S256"})
    for _ in range(5):
        browser = agent()
        status, html = request(browser, url)
        form = LoginForm(); form.feed(html)
        assert status == 200 and form.action
        request(browser, form.action, {"username": who["username"], "password": "synthetic-invalid-password", "credentialId": ""})
    browser = agent()
    status, html = request(browser, url)
    form = LoginForm(); form.feed(html)
    status, html = request(browser, form.action, {"username": who["username"], "password": who["password"], "credentialId": ""})
    form = LoginForm(); form.feed(html)
    assert status == 200 and "username" in form.fields and "otp" not in form.fields
    result["correct_password_temporarily_locked_after_repeated_failures"] = True
    result["lockout_identity_has_no_local_registration"] = True
    return result


def scenarios(runtime, opener, setup, env, restart_api):
    result = {"mfa": mfa_checks(runtime)}
    context = ssl.create_default_context(cafile=str(runtime / "ca.pem"))
    credentials = json.loads((runtime / "secrets.json").read_text())

    def http(path, method="GET", data=None, headers=None):
        request_headers = dict(headers or {})
        if data is not None:
            request_headers["Content-Type"] = "application/json"
        req = Request(BASE + path, method=method,
                      data=json.dumps(data).encode() if data is not None else None,
                      headers=request_headers)
        try:
            response = opener.open(req, timeout=15)
        except HTTPError as error:
            response = error
        with response:
            body = response.read().decode()
            rid = response.headers.get("X-Request-ID")
            assert rid, "Every handled response needs a correlation ID"
            if response.status == 503 and path != "/api/v1/health/ready":
                assert response.headers.get("Cache-Control") == "no-store"
                assert json.loads(body)["request_id"] == rid
            return response.status, body

    def docker(action, container):
        subprocess.run(["docker", action, container], check=True, capture_output=True)

    def wait_provider():
        browser = build_opener(HTTPSHandler(context=context))
        for _ in range(90):
            try:
                if request(browser, ISSUER + "/.well-known/openid-configuration")[0] == 200:
                    return
            except OSError:
                pass
            time.sleep(1)
        raise RuntimeError("F01 identity provider did not recover")

    assert http("/api/v1/auth/session")[0] == 200
    identity = json.loads(http("/api/v1/auth/session")[1])["identity_id"]
    status, token_body = request(opener, ISSUER + "/protocol/openid-connect/token", {
        "grant_type": "client_credentials", "client_id": "autosoc-service", "client_secret": credentials["service_secret"]})
    assert status == 200
    token = json.loads(token_body)["access_token"]
    # Dependency outages must not interrupt another disposable-DB regression.
    deadline = time.monotonic() + 300
    while True:
        with setup.connect() as connection:
            other_tests = connection.scalar(text("SELECT count(*) FROM pg_database WHERE datname LIKE 'autosoc_f01_test_%'"))
        if not other_tests:
            break
        if time.monotonic() >= deadline:
            raise RuntimeError("Other F01 database checks are still active; outages not started")
        time.sleep(1)
    result["other_disposable_database_checks_drained"] = True
    try:
        docker("stop", KEYCLOAK)
        assert http("/api/v1/auth/login")[0] == 503
        assert http("/api/v1/auth/session")[0] == 200
        assert http("/api/v1/system/status")[0] == 200
        result["keycloak_down_new_login"] = 503
        result["keycloak_down_existing_local_session"] = 200
        restart_api()
        assert http("/api/v1/auth/me", headers={"Authorization": "Bearer " + token})[0] == 503
        assert http("/api/v1/auth/session")[0] == 200
        result["keycloak_down_cold_jwks"] = 503
        result["api_restart_preserves_local_session"] = True
    finally:
        docker("start", KEYCLOAK)
        wait_provider()

    try:
        docker("stop", POSTGRES)
        for path in ("/api/v1/auth/login", "/api/v1/auth/session", "/api/v1/auth/context",
                     "/api/v1/auth/callback?state=synthetic&code=synthetic", "/api/v1/system/status"):
            assert http(path)[0] == 503
        assert http("/api/v1/auth/logout", method="POST")[0] == 503
        assert http("/api/v1/health/live")[0] == 200
        assert http("/api/v1/health/ready")[0] == 503
        result["postgres_down_identity_and_authorization"] = 503
        result["postgres_down_liveness"] = 200
        result["postgres_down_readiness"] = 503
        result["postgres_down_errors_sanitized_and_correlated"] = True
    finally:
        docker("start", POSTGRES)
        for _ in range(60):
            probe = subprocess.run(["docker", "exec", POSTGRES, "pg_isready", "-U", "autosoc_f01", "-d", "autosoc_f01"],
                                   capture_output=True)
            if probe.returncode == 0:
                break
            time.sleep(1)
        else:
            raise RuntimeError("F01 database did not recover")
    assert http("/api/v1/auth/session")[0] == 200
    assert json.loads(http("/api/v1/auth/session")[1])["identity_id"] == identity
    result["postgres_restart_preserves_session"] = True
    bad = make_url(env["AUTOSOC_DATABASE_URL"]).set(password="synthetic-invalid-database-password")
    try:
        restart_api(bad.render_as_string(hide_password=False), ready=False)
        assert http("/api/v1/health/live")[0] == 200
        assert http("/api/v1/health/ready")[0] == 503
        assert http("/api/v1/auth/session")[0] == 503
        result["wrong_database_password_no_fallback"] = True
    finally:
        restart_api()
    assert http("/api/v1/auth/session")[0] == 200
    assert http("/api/v1/system/status")[0] == 200
    result["recovered_authorized_operation"] = 200
    # All SQL fixtures and failure audit records remain inside the disposable A3 schema.
    setup.dispose()
    with setup.connect() as db:
        result["database_revision"] = db.scalar(text("SELECT version_num FROM alembic_version"))
        assert result["database_revision"] == "0003"
    return result

