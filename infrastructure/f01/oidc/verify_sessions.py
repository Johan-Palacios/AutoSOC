"""Real Keycloak BFF + CLI lifecycle in a disposable PostgreSQL schema.

HTTP user-agent harness; no frontend, ROPC or authentication mocks.
All destructive checks affect only the newly generated a2_test_* schema.
"""
import argparse
import http.cookiejar
import json
import os
import ssl
import subprocess
import sys
import time
from pathlib import Path
from uuid import uuid4

from sqlalchemy import create_engine, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from autosoc.persistence.identity_models import UserSession
from autosoc.persistence.models import AuditLog
from autosoc.security.oidc import OIDCVerifier
from autosoc.security.routes import SESSION, CSRF
from autosoc.security.sessions import digest, utcnow
from datetime import timedelta
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPSHandler, HTTPCookieProcessor, Request, build_opener

from verify import ISSUER, LoginForm, human_token, request

BASE = "https://localhost:58001"
AUTH = BASE + "/api/v1/auth/"


def verify(runtime):
    root = Path(__file__).resolve().parents[3]
    python = str(root / "apps/api/.venv/bin/python")
    password = (root / "infrastructure/f01/.runtime/lab.env").read_text().strip().split("=", 1)[1]
    url = "postgresql+psycopg://autosoc_f01:" + password + "@127.0.0.1:55433/autosoc_f01"
    admin = create_engine(url)
    schema = "a2_test_" + uuid4().hex
    with admin.begin() as connection:
        connection.execute(text('CREATE SCHEMA "' + schema + '"'))
    scoped = make_url(url).update_query_dict({"options": "-csearch_path=" + schema}).render_as_string(hide_password=False)
    engine = create_engine(scoped)
    env = dict(os.environ, AUTOSOC_DATABASE_URL=scoped, AUTOSOC_OIDC_ISSUER=ISSUER,
               AUTOSOC_OIDC_AUDIENCE="autosoc-api", AUTOSOC_OIDC_CA_FILE=str(runtime / "ca.pem"),
               AUTOSOC_OIDC_HUMAN_CLIENTS='["autosoc-human","autosoc-bff"]',
               AUTOSOC_OIDC_SERVICE_CLIENTS='["autosoc-service","autosoc-wrong"]')
    credentials = json.loads((runtime / "secrets.json").read_text())
    context = ssl.create_default_context(cafile=str(runtime / "ca.pem"))
    jar = http.cookiejar.CookieJar()
    opener = build_opener(HTTPSHandler(context=context), HTTPCookieProcessor(jar))
    process = None
    results = {}
    approval = runtime / ("approval-" + schema + ".json")

    def start_api():
        child = subprocess.Popen([python, str(Path(__file__).with_name("run_api.py")), str(runtime), "--bff"],
                                 cwd=root, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(60):
            if child.poll() is not None:
                raise RuntimeError("lab BFF API exited")
            try:
                if request(opener, BASE + "/api/v1/health/ready")[0] == 200:
                    return child
            except OSError:
                pass
            time.sleep(1)
        child.terminate()
        child.wait(timeout=10)
        raise RuntimeError("lab BFF API did not become ready")

    def stop_api(child):
        child.terminate()
        try:
            child.wait(timeout=10)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait()

    def cli(arguments, token=None, expected=0):
        completed = subprocess.run([python, "-m", "autosoc.security.cli", *arguments],
                                   input=(token + "\n") if token else "", text=True, env=env,
                                   cwd=root, capture_output=True)
        if completed.returncode != expected:
            raise RuntimeError("local administrative lifecycle check failed")
        return json.loads(completed.stdout)

    def login():
        status, html = request(opener, AUTH + "login")
        # With an existing IdP SSO cookie, redirect may finish without another form.
        if status != 200 or '"identity_id"' not in html:
            form = LoginForm()
            form.feed(html)
            if status != 200 or not form.action:
                # Expected final failure for a locally unregistered/disabled user.
                return status, html
            target = urlsplit(form.action)
            assert target.scheme == "https" and target.netloc == "localhost:58443"
            return request(opener, form.action, {"username": credentials["username"],
                                                 "password": credentials["password"], "credentialId": ""})
        return status, html

    def cookies(name):
        return next(c.value for c in jar if c.name == name)

    try:
        subprocess.run([python, "-m", "alembic", "upgrade", "head"],
                       cwd=root / "apps/api", env=env, check=True, capture_output=True)
        process = start_api()
        # Verified external user must remain operationally denied before bootstrap.
        results["unregistered_human"] = login()[0]
        human = human_token(build_opener(HTTPSHandler(context=context),
                                         HTTPCookieProcessor(http.cookiejar.CookieJar())), credentials)
        verifier = OIDCVerifier(ISSUER, "autosoc-api", ca_file=str(runtime / "ca.pem"),
                                allowed_clients=frozenset({"autosoc-human", "autosoc-service"}))
        identity = verifier.verify_access_token(human["access_token"])
        organization = uuid4()
        approval.write_text(json.dumps({"issuer": ISSUER, "subject": identity.subject,
                                       "organization_id": str(organization), "organization_name": "A2 laboratory"}))
        approval.chmod(0o600)
        first = cli(["bootstrap", "--approval", str(approval)], human["access_token"])
        second = cli(["bootstrap", "--approval", str(approval)], human["access_token"])
        assert first["result"] == second["result"]
        user_id = first["result"]
        results["bootstrap_idempotent"] = True
        status, body = login()
        results["human_session"] = status
        assert json.loads(body)["organization_id"] == str(organization)
        saved = cookies(SESSION)
        process_before = process.pid
        stop_api(process)
        process = start_api()
        results["session_after_api_restart"] = request(opener, AUTH + "session")[0]
        assert process.pid != process_before
        # One-session revocation through restricted CLI, then replay old cookie.
        with Session(engine) as db:
            session_id = db.get(UserSession, digest(saved)).id
        cli(["revoke", "--user", user_id, "--session", str(session_id)])
        results["specific_revocation"] = request(opener, AUTH + "session")[0]
        assert login()[0] == 200
        csrf = cookies(CSRF)
        req = Request(AUTH + "logout", data=b"", method="POST",
                      headers={"Origin": BASE, "X-CSRF-Token": csrf})
        with opener.open(req, timeout=15) as response:
            results["logout"] = response.status
        results["after_logout"] = request(opener, AUTH + "session")[0]
        assert login()[0] == 200
        with Session(engine) as db, db.begin():
            row = db.get(UserSession, digest(cookies(SESSION)))
            row.expires_at = utcnow() - timedelta(seconds=1)
        results["absolute_expiry"] = request(opener, AUTH + "session")[0]
        # Provision a second real verified human through the CLI before
        # disabling the first administrator. The safeguard itself is tested.
        backup = human_token(build_opener(HTTPSHandler(context=context),
                                          HTTPCookieProcessor(http.cookiejar.CookieJar())),
                             {"username": credentials["backup_username"], "password": credentials["backup_password"]})
        cli(["register-human", "--organization", str(organization), "--role", "Administrator"], backup["access_token"])
        results["second_verified_administrator"] = True
        assert login()[0] == 200
        cli(["disable", "--kind", "human", "--identity", user_id])
        results["disabled_existing_session"] = request(opener, AUTH + "session")[0]
        results["disabled_new_login"] = login()[0]
        status, body = request(opener, ISSUER + "/protocol/openid-connect/token", {
            "grant_type": "client_credentials", "client_id": "autosoc-service",
            "client_secret": credentials["service_secret"]})
        assert status == 200
        service_token = json.loads(body)["access_token"]
        results["unregistered_service"] = request(opener, AUTH + "context", token=service_token)[0]
        registered = cli(["register-service", "--organization", str(organization),
                          "--permission", "alerts:ingest"], service_token)
        status, body = request(opener, AUTH + "context", token=service_token)
        service = json.loads(body)
        assert service["organization_id"] == str(organization) and service["role"] is None
        assert service["permissions"] == ["alerts:ingest"]
        results["registered_service"] = status
        results["service_as_human_session"] = request(opener, AUTH + "session", token=service_token)[0]
        cli(["bootstrap", "--approval", str(approval)], service_token, expected=1)
        results["service_bootstrap_denied"] = True
        cli(["disable", "--kind", "service", "--identity", registered["result"]])
        results["disabled_service"] = request(opener, AUTH + "context", token=service_token)[0]
        status, body = request(opener, ISSUER + "/protocol/openid-connect/token", {
            "grant_type": "client_credentials", "client_id": "autosoc-wrong",
            "client_secret": credentials["wrong_secret"]})
        results["wrong_audience_service"] = request(opener, AUTH + "context",
                                                    token=json.loads(body)["access_token"])[0]
        with Session(engine) as db:
            events = db.scalars(select(AuditLog)).all()
            actions = {e.action for e in events}
            assert {"bootstrap.completed", "bootstrap.denied", "session.created", "session.revoked",
                    "session.logout", "human.disabled", "service.registered", "service.disabled",
                    "service.authenticated", "login.denied"} <= actions
            serialized = str([(e.actor_id, e.reason, e.action) for e in events])
            assert all(secret not in serialized for secret in
                       (saved, service_token, human["access_token"], credentials["password"]))
            assert any(e.actor_type == "human" and e.actor_id == user_id for e in events)
            results["audit_sanitized"] = True
        expected = {
            "unregistered_human": 401, "bootstrap_idempotent": True, "human_session": 200,
            "session_after_api_restart": 200, "specific_revocation": 401,
            "logout": 200, "after_logout": 401, "absolute_expiry": 401,
            "disabled_existing_session": 401, "disabled_new_login": 401,
            "second_verified_administrator": True,
            "unregistered_service": 401, "registered_service": 200,
            "service_as_human_session": 401, "service_bootstrap_denied": True,
            "disabled_service": 401, "wrong_audience_service": 401, "audit_sanitized": True,
        }
        assert results == expected, results
        print(json.dumps(results, indent=2))
    finally:
        if process:
            stop_api(process)
        approval.unlink(missing_ok=True)
        engine.dispose()
        with admin.begin() as connection:
            connection.execute(text('DROP SCHEMA "' + schema + '" CASCADE'))
        admin.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runtime", type=Path)
    verify(parser.parse_args().runtime)
