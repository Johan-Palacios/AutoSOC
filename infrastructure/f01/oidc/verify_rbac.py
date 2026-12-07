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

from verify import ISSUER, LoginForm, human_token, request, configure_mfa, complete_login
from database_lab import scoped_environment, grant_schema, child_environment

BASE = "https://localhost:58001"
AUTH = BASE + "/api/v1/auth/"


def verify_rbac(runtime, database_security=False, security_consolidation=False,
                f01_b_ingestion=False):
    configure_mfa(runtime)
    root = Path(__file__).resolve().parents[3]
    python = str(root / "apps/api/.venv/bin/python")
    schema = "a3_test_" + uuid4().hex
    admin, engine, env = scoped_environment(schema, os.environ)
    env.update(AUTOSOC_OIDC_ISSUER=ISSUER, AUTOSOC_OIDC_AUDIENCE="autosoc-api",
               AUTOSOC_OIDC_CA_FILE=str(runtime/"ca.pem"),
               AUTOSOC_OIDC_HUMAN_CLIENTS='["autosoc-human","autosoc-bff"]',
               AUTOSOC_OIDC_SERVICE_CLIENTS='["autosoc-service","autosoc-wrong"]')
    credentials = json.loads((runtime / "secrets.json").read_text())
    context = ssl.create_default_context(cafile=str(runtime / "ca.pem"))
    jar = http.cookiejar.CookieJar()
    opener = build_opener(HTTPSHandler(context=context), HTTPCookieProcessor(jar))
    process = None
    results = {}
    approval = runtime / ("approval-" + schema + ".json")

    def start_api(*, ready=True):
        child = subprocess.Popen([python, str(Path(__file__).with_name("run_api.py")), str(runtime), "--bff"],
                                 cwd=root, env=child_environment(env, "api"), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(60):
            if child.poll() is not None:
                raise RuntimeError("lab BFF API exited")
            try:
                if request(opener, BASE + ("/api/v1/health/ready" if ready else "/api/v1/health/live"))[0] == 200:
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

    def restart_api(database_url=None, *, ready=True):
        nonlocal process
        stop_api(process)
        process = None
        previous = env["AUTOSOC_DATABASE_URL"]
        try:
            if database_url:
                env["AUTOSOC_DATABASE_URL"] = database_url
            process = start_api(ready=ready)
        finally:
            env["AUTOSOC_DATABASE_URL"] = previous

    def cli(arguments, token=None, expected=0):
        completed = subprocess.run([python, "-m", "autosoc.security.cli", *arguments],
                                   input=(token + "\n") if token else "", text=True, env=child_environment(env, "bootstrap"),
                                   cwd=root, capture_output=True)
        if completed.returncode != expected:
            raise RuntimeError("local administrative lifecycle check failed")
        value = json.loads(completed.stdout)
        if expected == 0:
            assert value["database_role"] == "autosoc_f01_bootstrap"
        return value

    def login(agent=opener, who=credentials):
        status, html = request(agent, AUTH + "login")
        return complete_login(agent, status, html, who)

    def cookies(name):
        return next(c.value for c in jar if c.name == name)

    try:
        subprocess.run([python, "-m", "alembic", "upgrade", "head"],
                       cwd=root / "apps/api", env=env, check=True, capture_output=True)
        grant_schema(admin, schema)
        process = start_api()
        from a3_scenarios import scenarios
        verifier = OIDCVerifier(ISSUER, "autosoc-api", ca_file=str(runtime / "ca.pem"),
                                allowed_clients=frozenset({"autosoc-human", "autosoc-service"}))
        def drain_worker(max_jobs):
            completed = subprocess.run([python, "-m", "autosoc.worker", "--drain", str(max_jobs)],
                                       cwd=root, env=child_environment(env, "worker"),
                                       capture_output=True, text=True)
            if completed.returncode:
                lines = completed.stderr.strip().splitlines()
                diagnostic = next((line for line in reversed(lines) if "Error:" in line),
                                  "no diagnostic")
                if any(marker in diagnostic.lower() for marker in ("password", "secret", "token", "postgresql://")):
                    diagnostic = "sensitive worker diagnostic suppressed"
                raise RuntimeError(f"restricted worker validation failed ({completed.returncode}): {diagnostic[:200]}")
            value = json.loads(completed.stdout)
            if value.get("database_role") != "autosoc_f01_worker":
                raise RuntimeError("worker database identity mismatch")
            return value

        def abandon_worker_claim():
            completed = subprocess.run([python, str(Path(__file__).with_name("abandon_worker.py"))],
                                       cwd=root, env=child_environment(env, "worker"),
                                       capture_output=True, text=True)
            if completed.returncode:
                raise RuntimeError("restricted worker abandonment fixture failed")
            return json.loads(completed.stdout)

        def restart_api():
            nonlocal process
            stop_api(process)
            process = start_api()
            return process.pid

        def restart_postgres():
            nonlocal process
            stop_api(process)
            process = None
            subprocess.run(["docker", "restart", "autosoc-f01-postgres-1"],
                           capture_output=True, text=True, check=True)
            for _ in range(90):
                health = subprocess.run(["docker", "inspect", "--format", "{{.State.Health.Status}}",
                                         "autosoc-f01-postgres-1"],
                                        capture_output=True, text=True, check=True).stdout.strip()
                if health == "healthy":
                    process = start_api()
                    return process.pid
                time.sleep(1)
            raise RuntimeError("F01 PostgreSQL did not recover after its isolated restart")
        results = scenarios(opener, context, credentials, login, cli, engine, approval, verifier,
                            include_ingestion=f01_b_ingestion, worker_drain=drain_worker,
                            restart_api=restart_api, worker_abandon=abandon_worker_claim,
                            restart_postgres=restart_postgres)
        if database_security or security_consolidation:
            from a4_scenarios import scenarios as database_scenarios
            results = {"authorization": results, "database": database_scenarios(engine, env)}
        if security_consolidation:
            from a5_scenarios import scenarios as security_scenarios
            results["security"] = security_scenarios(runtime, opener, engine, env, restart_api)
        print(json.dumps(results, indent=2))

    finally:
        if process:
            stop_api(process)
        approval.unlink(missing_ok=True)
        engine.dispose()
        admin.dispose()
        with admin.begin() as connection:
            connection.execute(text('DROP SCHEMA "' + schema + '" CASCADE'))
        admin.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runtime", type=Path)
    parser.add_argument("--database-security", action="store_true")
    parser.add_argument("--security-consolidation", action="store_true")
    parser.add_argument("--f01-b-ingestion", action="store_true",
                        help="extend the existing real A.3 harness with F01-B ingestion and restricted-worker flow")
    args = parser.parse_args()
    verify_rbac(args.runtime, args.database_security, args.security_consolidation, args.f01_b_ingestion)
