"""Real A.3 resource authorization in a disposable PostgreSQL schema.

HTTP user-agent harness; no frontend, ROPC or authentication mocks.
All destructive checks affect only the newly generated a3_test_* schema.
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


def verify_rbac(runtime):
    root = Path(__file__).resolve().parents[3]
    python = str(root / "apps/api/.venv/bin/python")
    password = (root / "infrastructure/f01/.runtime/lab.env").read_text().strip().split("=", 1)[1]
    url = "postgresql+psycopg://autosoc_f01:" + password + "@127.0.0.1:55433/autosoc_f01"
    admin = create_engine(url)
    schema = "a3_test_" + uuid4().hex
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

    def login(agent=opener, who=credentials):
        status, html = request(agent, AUTH + "login")
        # With an existing IdP SSO cookie, redirect may finish without another form.
        if status != 200 or '"identity_id"' not in html:
            form = LoginForm()
            form.feed(html)
            if status != 200 or not form.action:
                # Expected final failure for a locally unregistered/disabled user.
                return status, html
            target = urlsplit(form.action)
            assert target.scheme == "https" and target.netloc == "localhost:58443"
            return request(agent, form.action, {"username": who["username"],
                                                 "password": who["password"], "credentialId": ""})
        return status, html

    def cookies(name):
        return next(c.value for c in jar if c.name == name)

    try:
        subprocess.run([python, "-m", "alembic", "upgrade", "head"],
                       cwd=root / "apps/api", env=env, check=True, capture_output=True)
        process = start_api()
        from a3_scenarios import scenarios
        verifier = OIDCVerifier(ISSUER, "autosoc-api", ca_file=str(runtime / "ca.pem"),
                                allowed_clients=frozenset({"autosoc-human", "autosoc-service"}))
        results = scenarios(opener, context, credentials, login, cli, engine, approval, verifier)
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
    verify_rbac(parser.parse_args().runtime)
