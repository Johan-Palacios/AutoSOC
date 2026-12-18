"""Real A.3 scenario body used by the isolated Keycloak/PG harness."""
import http.cookiejar
import json
from uuid import UUID, uuid4
from urllib.error import HTTPError
from urllib.request import HTTPSHandler, HTTPCookieProcessor, Request, build_opener

from sqlalchemy import select
from sqlalchemy.orm import Session

from autosoc.persistence.models import AuditLog, Incident, Organization
from autosoc.persistence.work import ingest
from verify import ISSUER, human_token, request


def scenarios(opener, context, credentials, login, cli, engine, approval, verifier,
              *, include_ingestion=False, worker_drain=None, restart_api=None,
              worker_abandon=None, restart_postgres=None):
    base = "https://localhost:58001"
    auth = base + "/api/v1/auth/"
    def agent():
        return build_opener(HTTPSHandler(context=context), HTTPCookieProcessor(http.cookiejar.CookieJar()))
    analyst, orgb = agent(), agent()
    primary = human_token(agent(), credentials)
    principal = verifier.verify_access_token(primary["access_token"])
    org_a, org_b = uuid4(), uuid4()
    approval.write_text(json.dumps({"issuer": ISSUER, "subject": principal.subject,
                                   "organization_id": str(org_a), "organization_name": "SYNTHETIC A3 A"}))
    approval.chmod(0o600)
    admin_id = cli(["bootstrap", "--approval", str(approval)], primary["access_token"])["result"]
    backup_credentials = {"username": credentials["backup_username"], "password": credentials["backup_password"]}
    backup = human_token(agent(), backup_credentials)
    analyst_id = cli(["register-human", "--organization", str(org_a), "--role", "SOC Analyst"],
                     backup["access_token"])["result"]
    foreign_credentials = {"username": credentials["a3_username"], "password": credentials["a3_password"]}
    foreign = human_token(agent(), foreign_credentials)
    with Session(engine) as db, db.begin():
        db.add(Organization(id=org_b, name="SYNTHETIC A3 B"))
    cli(["register-human", "--organization", str(org_b), "--role", "Administrator"], foreign["access_token"])
    cases = {}
    with Session(engine) as db, db.begin():
        for org in (org_a, org_b):
            alert, _ = ingest(db, org, "synthetic-a3-" + str(org), "HIGH", "P1", uuid4(), "synthetic-lab")
            db.flush()
            cases[org] = db.scalar(select(Incident.id).where(Incident.alert_id == alert))

    def cookie_value(browser, name):
        return next(c.value for processor in browser.handlers if isinstance(processor, HTTPCookieProcessor)
                    for c in processor.cookiejar if c.name == name)

    def write(method, url, body=None, browser=opener, token=None):
        headers = {"Content-Type": "application/json", "Origin": base}
        if token:
            headers["Authorization"] = "Bearer " + token
        else:
            headers["X-CSRF-Token"] = cookie_value(browser, "__Host-autosoc_csrf")
        req = Request(url, method=method, data=json.dumps(body).encode() if body else None, headers=headers)
        try:
            with browser.open(req, timeout=15) as response:
                return response.status, response.read().decode(), response.headers["X-Request-ID"]
        except HTTPError as error:
            return error.code, error.read().decode(), error.headers["X-Request-ID"]

    assert login()[0] == 200
    assert login(analyst, backup_credentials)[0] == 200
    assert login(orgb, foreign_credentials)[0] == 200
    a = base + "/api/v1/organizations/" + str(org_a)
    b = base + "/api/v1/organizations/" + str(org_b)
    case_a = a + "/cases/" + str(cases[org_a])
    results = {}
    results["authorized_case"] = request(analyst, case_a)[0]
    results["missing_permission"] = request(analyst, a + "/audit")[0]
    results["cross_organization"] = request(analyst, a + "/cases/" + str(cases[org_b]))[0]
    results["other_organization_path"] = request(analyst, b + "/cases")[0]
    results["organization_b_own_case"] = request(orgb, b + "/cases/" + str(cases[org_b]))[0]
    results["organization_b_cross_access"] = request(orgb, case_a)[0]
    status, page = request(analyst, a + "/cases?limit=1")
    assert status == 200 and json.loads(page)["total"] == 1
    assert json.loads(page)["items"][0]["id"] == str(cases[org_a])
    results["scoped_listing"] = True
    role_url = a + "/users/" + analyst_id + "/role"
    status, _, denial_correlation = write("PUT", role_url, {"role": "Administrator"}, analyst)
    results["limited_escalation"] = status
    results["administrator_delegation"] = write("PUT", role_url, {"role": "Administrator"})[0]
    results["duplicate_assignment"] = write("PUT", role_url, {"role": "Administrator"})[0]
    assert write("PUT", role_url, {"role": "SOC Analyst"})[0] == 200
    cookie = cookie_value(analyst, "__Host-autosoc_session")
    assert request(analyst, case_a)[0] == 200
    results["role_revoked"] = write("DELETE", role_url)[0]
    results["same_session_valid"] = request(analyst, auth + "session")[0]
    results["case_after_revocation"] = request(analyst, case_a)[0]
    results["session_cookie_unchanged"] = cookie == cookie_value(analyst, "__Host-autosoc_session")
    assert write("PUT", role_url, {"role": "Auditor"})[0] == 200
    results["auditor_read"] = request(analyst, a + "/audit")[0]

    status, body = request(opener, ISSUER + "/protocol/openid-connect/token", {
        "grant_type": "client_credentials", "client_id": "autosoc-service",
        "client_secret": credentials["service_secret"]})
    assert status == 200
    service = json.loads(body)["access_token"]
    service_permissions = ["cases:read"]
    if include_ingestion:
        service_permissions.append("alerts:ingest")
    service_identity = cli(["register-service", "--organization", str(org_a),
                            *[argument for permission in service_permissions
                              for argument in ("--permission", permission)]], service)
    results["service_case"] = request(opener, case_a, token=service)[0]
    results["service_administration"] = request(opener, a + "/users", token=service)[0]
    results["service_role_assignment"] = write("PUT", role_url, {"role": "Administrator"}, token=service)[0]
    results["service_cross_access"] = request(opener, b + "/cases", token=service)[0]
    if include_ingestion:
        if (worker_drain is None or restart_api is None or worker_abandon is None
                or restart_postgres is None):
            raise RuntimeError("restricted worker and API restart callbacks required for F01-B real scenario")
        from b_scenarios import scenarios as ingestion_scenarios
        results["operational_ingestion"] = ingestion_scenarios(
            opener, context, credentials, service, service_identity["result"], org_a, org_b,
            primary["access_token"], cli, engine, worker_drain, restart_api,
            worker_abandon, restart_postgres)
    with Session(engine) as db:
        events = db.scalars(select(AuditLog)).all()
        denial = next(e for e in events if e.correlation_id == UUID(denial_correlation))
        assert denial.actor_id == analyst_id and denial.resource_id == UUID(analyst_id)
        assert denial.result == "denied" and denial.details["permission"] == "roles:manage"
        assert any(e.action == "role.revoked" for e in events)
        assert any(e.action == "role.assigned" for e in events)
        values = str([(e.actor_id, e.reason, e.details) for e in events])
        assert all(secret not in values for secret in
                   (cookie, service, primary["access_token"], backup["access_token"], credentials["password"]))
    results["audit_correlation_and_sanitization"] = True
    expected = {"authorized_case": 200, "missing_permission": 403, "cross_organization": 404,
                "other_organization_path": 404, "organization_b_own_case": 200,
                "organization_b_cross_access": 404, "scoped_listing": True, "limited_escalation": 403,
                "administrator_delegation": 200, "duplicate_assignment": 200, "role_revoked": 200,
                "same_session_valid": 200, "case_after_revocation": 403, "session_cookie_unchanged": True,
                "auditor_read": 200, "service_case": 200, "service_administration": 403,
                "service_role_assignment": 403, "service_cross_access": 404,
                "audit_correlation_and_sanitization": True}
    ingestion_results = results.pop("operational_ingestion", None)
    assert results == expected, results
    if include_ingestion:
        assert ingestion_results is not None
        results["operational_ingestion"] = ingestion_results
    return results
