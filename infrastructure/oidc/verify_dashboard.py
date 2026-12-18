"""Real browser fixture: isolated schema, restricted API/worker, OIDC and MFA.

The browser runs as a subprocess while the temporary schema and API exist.
No credentials or browser state are printed or included in result output.
"""
import argparse
import http.cookiejar
import json
import os
import re
import ssl
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import HTTPSHandler, HTTPCookieProcessor, Request, build_opener
from uuid import uuid4

from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from autosoc.persistence.models import Incident, IngestReceipt, Organization
from autosoc.persistence.schema_revision import EXPECTED_SCHEMA_REVISION
from autosoc.database import runtime_engine
from autosoc.persistence.work import ingest
from autosoc.security.oidc import OIDCVerifier
from database_lab import child_environment, grant_schema, scoped_environment
from verify import ISSUER, configure_mfa, human_token, request

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "infrastructure"))
from autosoc_infra.paths import f01_tool_cache  # noqa: E402

PYTHON = Path(os.environ.get("F01_E2E_PYTHON", ROOT / "apps/api/.venv/bin/python"))
NODE = Path(os.environ.get("F01_E2E_NODE", f01_tool_cache(ROOT) / "node/node-v22.23.5-linux-x64/bin/node"))
BASE = os.environ.get("AUTOSOC_E2E_API_BASE", "https://localhost:58001")


def run(runtime):
    configure_mfa(runtime)
    schema = "f01c_test_" + uuid4().hex
    admin, engine, env = scoped_environment(schema, os.environ)
    approval = runtime / ("approval-" + schema + ".json")
    child = None
    try:
        subprocess.run(
            [str(PYTHON), "-m", "alembic", "upgrade", "head"],
            cwd=ROOT / "apps/api", env=env, check=True, capture_output=True,
        )
        grant_schema(admin, schema)
        # Probe with the exact restricted API role before launch so a database
        # identity/search_path/revision failure is reported without exposing
        # the URL, password, SQL parameters, or server diagnostics.
        api_probe = runtime_engine(env["AUTOSOC_DATABASE_URL"], "api")
        try:
            with api_probe.connect() as connection:
                role = connection.scalar(text("SELECT current_user"))
                revision = connection.scalar(text("SELECT version_num FROM alembic_version"))
        except DBAPIError as exc:
            sqlstate = getattr(getattr(exc, "orig", None), "sqlstate", None) or "unknown"
            raise RuntimeError("restricted API database probe failed (SQLSTATE " + sqlstate + ")") from None
        finally:
            api_probe.dispose()
        if role != "autosoc_f01_api":
            raise RuntimeError("restricted API database identity mismatch")
        if revision != EXPECTED_SCHEMA_REVISION:
            raise RuntimeError("restricted API schema revision mismatch (" + str(revision) + ")")
        env.update(
            AUTOSOC_OIDC_ISSUER=ISSUER,
            AUTOSOC_OIDC_AUDIENCE="autosoc-api",
            AUTOSOC_OIDC_CA_FILE=str(runtime / "ca.pem"),
            AUTOSOC_OIDC_HUMAN_CLIENTS='["autosoc-human","autosoc-bff"]',
            AUTOSOC_OIDC_SERVICE_CLIENTS='["autosoc-service","autosoc-wrong"]',
            AUTOSOC_DASHBOARD_DIRECTORY=str(ROOT / "apps/dashboard/dist"),
            AUTOSOC_BFF_SUCCESS_PATH="/",
        )
        credentials = json.loads((runtime / "secrets.json").read_text())
        context = ssl.create_default_context(cafile=str(runtime / "ca.pem"))
        opener = build_opener(
            HTTPSHandler(context=context),
            HTTPCookieProcessor(http.cookiejar.CookieJar()),
        )
        api_log_path = runtime / "api-startup.log"
        api_log = api_log_path.open("w", encoding="utf-8")
        api_log_path.chmod(0o600)
        child = subprocess.Popen(
            [str(PYTHON), str(ROOT / "infrastructure/oidc/run_api.py"),
             str(runtime), "--bff"],
            cwd=ROOT, env=child_environment(env, "api"),
            stdout=subprocess.DEVNULL, stderr=api_log,
        )
        api_log.close()
        last_health_status = None
        for _ in range(60):
            if child.poll() is not None:
                diagnostic = api_log_path.read_text(encoding="utf-8", errors="replace")
                failure = re.findall(r"\b([A-Za-z][A-Za-z0-9_]*(?:Error|Exception))\b", diagnostic)
                category = failure[-1] if failure else "startup failure"
                raise RuntimeError("isolated API exited before readiness (" + category + ")")
            try:
                last_health_status = request(opener, BASE + "/api/v1/health/ready")[0]
                if last_health_status == 200:
                    break
            except OSError:
                pass
            time.sleep(1)
        else:
            diagnostic = api_log_path.read_text(encoding="utf-8", errors="replace")
            failure = re.findall(r"\b([A-Za-z][A-Za-z0-9_]*(?:Error|Exception))\b", diagnostic)
            category = failure[-1] if failure else "no startup exception"
            status = str(last_health_status) if last_health_status is not None else "no response"
            raise RuntimeError(f"isolated API did not become ready (HTTP {status}; {category})")

        def cli(arguments, token=None):
            result = subprocess.run(
                [str(PYTHON), "-m", "autosoc.security.cli", *arguments],
                input=(token + "\n") if token else "", text=True,
                env=child_environment(env, "bootstrap"), cwd=ROOT, capture_output=True,
            )
            if result.returncode:
                raise RuntimeError("isolated bootstrap operation failed")
            value = json.loads(result.stdout)
            if value["database_role"] != "autosoc_f01_bootstrap":
                raise RuntimeError("bootstrap identity mismatch")
            return value["result"]

        identity = human_token(opener, credentials)
        verifier = OIDCVerifier(
            ISSUER, "autosoc-api", ca_file=str(runtime / "ca.pem"),
            allowed_clients=frozenset({"autosoc-human", "autosoc-service"}),
        )
        human = verifier.verify_access_token(identity["access_token"])
        organization = uuid4()
        approval.write_text(json.dumps({
            "issuer": ISSUER, "subject": human.subject,
            "organization_id": str(organization), "organization_name": "Synthetic F01 C",
        }))
        approval.chmod(0o600)
        cli(["bootstrap", "--approval", str(approval)], identity["access_token"])
        backup_credentials = {"username": credentials["backup_username"],
                              "password": credentials["backup_password"]}
        backup_opener = build_opener(
            HTTPSHandler(context=context),
            HTTPCookieProcessor(http.cookiejar.CookieJar()),
        )
        backup = human_token(backup_opener, backup_credentials)
        analyst = cli(["register-human", "--organization", str(organization),
                       "--role", "SOC Analyst"], backup["access_token"])
        foreign_organization = uuid4()
        with Session(engine) as db, db.begin():
            db.add(Organization(id=foreign_organization, name="Synthetic foreign organization"))
            db.flush()
            foreign_alert, _ = ingest(db, foreign_organization, "f01c-foreign-fixture",
                                      "HIGH", "P1", uuid4(), "synthetic-lab")
            db.flush()
            foreign_case = db.scalar(select(Incident.id).where(Incident.alert_id == foreign_alert))
        status, body = request(opener, ISSUER + "/protocol/openid-connect/token", {
            "grant_type": "client_credentials", "client_id": "autosoc-service",
            "client_secret": credentials["service_secret"],
        })
        if status != 200:
            raise RuntimeError("OIDC service login failed")
        service_token = json.loads(body)["access_token"]
        service = cli(["register-service", "--organization", str(organization),
                       "--permission", "alerts:ingest"], service_token)
        source = uuid4()
        cli(["register-source", "--organization", str(organization), "--service", service,
             "--source", str(source), "--kind", "synthetic"])
        fixture = json.loads((ROOT / "infrastructure/fixtures/alert_created_v1.json").read_text())
        fixture.update(event_id=str(uuid4()), organization_id=str(organization),
                       correlation_id=str(uuid4()), occurred_at=datetime.now(timezone.utc).isoformat(),
                       received_at=datetime.now(timezone.utc).isoformat())
        fixture["source"].update(id=str(source), external_id="f01c-browser-synthetic")
        fixture["payload"]["alert_id"] = str(uuid4())
        fixture["payload"]["title"] = "<img src=x onerror=alert(1)>"
        req = Request(
            BASE + "/api/v1/events", method="POST", data=json.dumps(fixture).encode(),
            headers={"Content-Type": "application/json", "Idempotency-Key": "f01c-browser",
                     "Authorization": "Bearer " + service_token},
        )
        with opener.open(req, timeout=20) as response:
            if response.status != 202:
                raise RuntimeError("synthetic event was not accepted")
            alert = json.load(response)["id"]
        # Seed enough independent rows to exercise cursor pagination in the
        # real browser flow. These records are synthetic and live only in this
        # temporary schema and the disposable Keycloak/PostgreSQL run.
        for index in range(30):
            page_fixture = json.loads((ROOT / "infrastructure/fixtures/alert_created_v1.json").read_text())
            page_fixture.update(event_id=str(uuid4()), organization_id=str(organization),
                                correlation_id=str(uuid4()), occurred_at=datetime.now(timezone.utc).isoformat(),
                                received_at=datetime.now(timezone.utc).isoformat())
            page_fixture["source"].update(id=str(source), external_id=f"f01c-page-{index:02d}")
            page_fixture["payload"]["alert_id"] = str(uuid4())
            page_fixture["payload"]["title"] = f"Synthetic pagination fixture {index + 1:02d}"
            page_request = Request(
                BASE + "/api/v1/events", method="POST", data=json.dumps(page_fixture).encode(),
                headers={"Content-Type": "application/json", "Idempotency-Key": f"f01c-page-{index:02d}",
                         "Authorization": "Bearer " + service_token},
            )
            with opener.open(page_request, timeout=20) as response:
                if response.status != 202:
                    raise RuntimeError("synthetic pagination event was not accepted")
        with Session(engine) as db:
            receipt = db.scalar(select(IngestReceipt).where(IngestReceipt.alert_id == alert))
            if receipt is None:
                raise RuntimeError("synthetic event receipt missing")
            case = str(receipt.case_id)
        worker = subprocess.run(
            [str(PYTHON), "-m", "autosoc.worker", "--drain", "100"], cwd=ROOT,
            env=child_environment(env, "worker"), capture_output=True, text=True,
        )
        if worker.returncode or json.loads(worker.stdout).get("database_role") != "autosoc_f01_worker":
            raise RuntimeError("restricted worker failed")
        browser_env = {
            key: value for key, value in os.environ.items()
            if "DATABASE_URL" not in key and key != "PGPASSWORD"
        }
        browser_env.update(
            F01_E2E_RUNTIME=str(runtime), F01_E2E_ORG=str(organization),
            F01_E2E_ALERT=alert, F01_E2E_CASE=case, F01_E2E_CA=str(runtime / "ca.pem"),
            F01_E2E_USER2=analyst, F01_E2E_FOREIGN_ORG=str(foreign_organization),
            F01_E2E_FOREIGN_CASE=str(foreign_case),
        )
        browser = subprocess.run(
            [str(NODE), "e2e/real.mjs"], cwd=ROOT / "apps/dashboard",
            env=browser_env, check=False,
        )
        if browser.returncode:
            raise RuntimeError("browser verification failed")
        print(json.dumps({"schema": "isolated", "ingest": 202,
                          "worker_role": "autosoc_f01_worker", "browser": "passed"}))
    finally:
        if child:
            child.terminate()
            try:
                child.wait(timeout=10)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()
        approval.unlink(missing_ok=True)
        engine.dispose()
        with admin.begin() as connection:
            connection.execute(text('DROP SCHEMA "' + schema + '" CASCADE'))
        admin.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runtime", type=Path)
    run(parser.parse_args().runtime.resolve())
