"""Real PostgreSQL/HTTP authorization; only the external OIDC exchange is simulated."""

from concurrent.futures import ThreadPoolExecutor
from uuid import UUID, uuid4

import pytest
from sqlalchemy import delete, select
from sqlalchemy.orm import Session
from fastapi.testclient import TestClient

from autosoc.domain.access import Role
from autosoc.persistence.identity_models import RoleGrant
from autosoc.persistence.models import (
    AuditLog,
    Incident,
    Membership,
    Organization,
    User,
)
from autosoc.persistence.work import ingest
from autosoc.security.authorization import (
    AuthorizationDenied,
    change_role,
    effective_permissions,
    initialize_catalog,
    require,
)
from autosoc.security.internal import IdentityContext, IdentityState, provision_user
from autosoc.security.oidc import TokenIdentity
from autosoc.security.routes import CSRF, SESSION
from test_sessions_http import web as web, login, IDENTITY
from test_postgres import db as db, pytestmark as pytestmark


@pytest.fixture
def lab(web):
    http, app, engine, uid = web
    org_b = uuid4()
    with Session(engine) as session, session.begin():
        org_a = session.scalar(
            select(Membership.organization_id).where(Membership.user_id == uid)
        )
        session.add(Organization(id=org_b, name="SYNTHETIC B"))
        session.flush()
        target = provision_user(
            session,
            TokenIdentity(IDENTITY.issuer, "target", "bff", frozenset()),
            org_a,
            Role.SOC_ANALYST,
            frozenset({"bff"}),
            uuid4(),
        )
        foreign = provision_user(
            session,
            TokenIdentity(IDENTITY.issuer, "foreign", "bff", frozenset()),
            org_b,
            Role.ADMINISTRATOR,
            frozenset({"bff"}),
            uuid4(),
        )
        cases = {org_a: [], org_b: []}
        alerts = {org_a: [], org_b: []}
        for org, count in ((org_a, 3), (org_b, 2)):
            for n in range(count):
                alert, _ = ingest(
                    session,
                    org,
                    "synthetic-a3-" + str(org) + "-" + str(n),
                    "HIGH",
                    "P1",
                    uuid4(),
                    "synthetic-fixture",
                )
                session.flush()
                cases[org].append(
                    session.scalar(
                        select(Incident.id).where(Incident.alert_id == alert)
                    )
                )
                alerts[org].append(alert)
    return http, app, engine, uid, org_a, org_b, target, foreign, cases, alerts


def set_role(engine, uid, role):
    with Session(engine) as db, db.begin():
        db.scalar(select(Membership).where(Membership.user_id == uid)).role = role


def headers(http):
    return {"Origin": "https://testserver", "X-CSRF-Token": http.cookies.get(CSRF)}


def test_dashboard_aggregates_and_processing_are_scoped(lab):
    http, _, engine, uid, org, other, *_ = lab
    login(http)
    overview = http.get(f"/api/v1/organizations/{org}/overview")
    assert overview.status_code == 200
    assert overview.json() == {"alerts_total": 3, "alerts_critical": 0, "cases_open": 3}
    assert http.get(f"/api/v1/organizations/{other}/overview").status_code == 404
    page = http.get(f"/api/v1/organizations/{org}/processing", params={"limit": 1})
    assert page.status_code == 200
    assert page.json()["total"] == 3
    assert len(page.json()["items"]) == 1
    assert set(page.json()["items"][0]) == {
        "id",
        "case_id",
        "state",
        "attempts",
        "due_at",
    }
    assert http.get(f"/api/v1/organizations/{other}/processing").status_code == 404
    set_role(engine, uid, Role.AUDITOR)
    assert http.get(f"/api/v1/organizations/{org}/processing").status_code == 403
    assert http.get(f"/api/v1/organizations/{org}/overview").json() == {
        "alerts_total": None,
        "alerts_critical": None,
        "cases_open": None,
    }
    set_role(engine, uid, Role.EXECUTIVE_VIEWER)
    assert http.get(f"/api/v1/organizations/{org}/overview").json()["alerts_total"] == 3
    assert http.get(f"/api/v1/organizations/{org}/processing").status_code == 403


@pytest.mark.parametrize(
    "role,expected",
    [
        (Role.ADMINISTRATOR, 200),
        (Role.SECURITY_MANAGER, 200),
        (Role.SOC_ANALYST, 200),
        (Role.OPERATOR, 200),
        (Role.APPROVER, 200),
        (Role.AUDITOR, 403),
        (Role.EXECUTIVE_VIEWER, 403),
        (None, 403),
    ],
)
def test_matrix_connected_to_http(lab, role, expected):
    http, _, engine, uid, org, _, _, _, cases, _ = lab
    set_role(engine, uid, role)
    login(http)
    response = http.get(f"/api/v1/organizations/{org}/cases/{cases[org][0]}")
    assert response.status_code == expected
    assert http.get("/api/v1/auth/session").status_code == 200


@pytest.mark.parametrize("kind", ["alerts", "cases"])
def test_resource_scope_lists_counts_and_cursor(lab, kind):
    http, _, _, _, org, other, _, _, cases, alerts = lab
    login(http)
    ids = alerts if kind == "alerts" else cases
    base = f"/api/v1/organizations/{org}/{kind}"
    assert http.get(base + "/" + str(ids[org][0])).status_code == 200
    foreign = http.get(base + "/" + str(ids[other][0]))
    missing = http.get(base + "/" + str(uuid4()))
    assert foreign.status_code == missing.status_code == 404
    assert foreign.json()["title"] == missing.json()["title"]
    assert http.get(f"/api/v1/organizations/{other}/{kind}").status_code == 404
    first = http.get(base, params={"limit": 1}).json()
    assert first["total"] == 3 and first["next_cursor"]
    seen = [row["id"] for row in first["items"]]
    cursor = first["next_cursor"]
    while cursor:
        page = http.get(base, params={"limit": 1, "cursor": cursor}).json()
        assert page["total"] == 3
        seen.extend(row["id"] for row in page["items"])
        cursor = page["next_cursor"]
    assert len(seen) == len(set(seen)) == 3
    assert set(seen) == {str(i) for i in ids[org]}
    assert (
        http.get(base, params={"limit": 2, "cursor": first["next_cursor"]}).status_code
        == 422
    )
    assert (
        http.get(
            base, params={"limit": 1, "cursor": first["next_cursor"] + "bad"}
        ).status_code
        == 422
    )
    assert http.get(base, params={"organization_id": str(other)}).status_code == 422


@pytest.mark.parametrize(
    "params",
    [
        {"limit": 0},
        {"limit": 101},
        {"severity": "INVALID"},
        {"q": "x" * 129},
        {"sql": "select everything"},
    ],
)
def test_query_validation(lab, params):
    http, _, _, _, org, *_ = lab
    login(http)
    assert (
        http.get(f"/api/v1/organizations/{org}/cases", params=params).status_code == 422
    )


def test_filters_cannot_disclose_other_organizations(lab):
    http, _, _, _, org, other, *_ = lab
    login(http)
    base = f"/api/v1/organizations/{org}/alerts"
    assert http.get(base, params={"q": str(other)}).json()["total"] == 0
    assert http.get(base, params={"severity": "CRITICAL"}).json()["total"] == 0
    assert http.get(base, params={"q": "%"}).json()["total"] == 0
    response = http.get(f"/api/v1/organizations/{org}/cases", params={"status": "open"})
    assert response.json()["total"] == 3


def test_anonymous_invalid_cookie_and_claim_headers(lab):
    http, _, _, _, org, *_ = lab
    base = f"/api/v1/organizations/{org}/cases"
    assert http.get(base).status_code == 401
    http.cookies.set(SESSION, "not-valid", domain="testserver.local", path="/")
    assert (
        http.get(
            base,
            headers={
                "X-Role": "Administrator",
                "X-User": "admin",
                "X-Organization-ID": str(org),
            },
        ).status_code
        == 401
    )


def test_database_grants_revoked_without_new_session(lab):
    http, _, engine, _, org, *_ = lab
    login(http)
    cookie = http.cookies.get(SESSION)
    base = f"/api/v1/organizations/{org}/cases"
    assert http.get(base).status_code == 200
    with Session(engine) as db, db.begin():
        db.execute(
            delete(RoleGrant).where(
                RoleGrant.role == str(Role.SOC_ANALYST),
                RoleGrant.permission == "cases:read",
            )
        )
        initialize_catalog(db)
    assert http.get(base).status_code == 403
    assert http.cookies.get(SESSION) == cookie
    assert "cases:read" not in http.get("/api/v1/auth/context").json()["permissions"]


def test_admin_assignment_revocation_and_scope(lab):
    http, app, engine, uid, org, other, target, foreign, cases, _ = lab
    set_role(engine, uid, Role.ADMINISTRATOR)
    login(http)
    endpoint = f"/api/v1/organizations/{org}/users/{target}/role"
    # A second user has an already valid session; permission changes must affect it.
    with Session(engine.api_engine) as db, db.begin():
        token, csrf = app.state.session_manager.create(
            db, TokenIdentity(IDENTITY.issuer, "target", "bff", frozenset()), uuid4()
        )
    with TestClient(app, base_url="https://testserver") as target_http:
        target_http.cookies.set(SESSION, token, domain="testserver.local", path="/")
        case = f"/api/v1/organizations/{org}/cases/{cases[org][0]}"
        assert target_http.get(case).status_code == 200
        assert http.put(endpoint, json={"role": "Auditor"}).status_code == 403
        for _ in range(2):
            assert (
                http.put(
                    endpoint, json={"role": "Auditor"}, headers=headers(http)
                ).status_code
                == 200
            )
        assert target_http.get(case).status_code == 403
        assert target_http.get("/api/v1/auth/session").status_code == 200
        assert target_http.cookies.get(SESSION) == token
        for _ in range(2):
            assert http.delete(endpoint, headers=headers(http)).status_code == 200
        assert target_http.get("/api/v1/auth/context").json()["role"] is None
        assert target_http.get(case).status_code == 403
    assert (
        http.put(
            endpoint, json={"role": "Administrator"}, headers=headers(http)
        ).status_code
        == 200
    )
    own = f"/api/v1/organizations/{org}/users/{uid}/role"
    assert (
        http.put(own, json={"role": "Administrator"}, headers=headers(http)).status_code
        == 403
    )
    assert http.delete(own, headers=headers(http)).status_code == 403
    assert (
        http.put(
            f"/api/v1/organizations/{org}/users/{foreign}/role",
            json={"role": "Administrator"},
            headers=headers(http),
        ).status_code
        == 404
    )
    assert (
        http.put(
            f"/api/v1/organizations/{other}/users/{foreign}/role",
            json={"role": "Administrator"},
            headers=headers(http),
        ).status_code
        == 404
    )


@pytest.mark.parametrize(
    "body",
    [
        {"role": "Administrator", "permissions": ["anything"]},
        {"role": "unknown"},
        {"role": "Auditor", "organization_id": "other"},
    ],
)
def test_assignment_body_cannot_supply_authority(lab, body):
    http, _, engine, uid, org, _, target, *_ = lab
    set_role(engine, uid, Role.ADMINISTRATOR)
    login(http)
    assert (
        http.put(
            f"/api/v1/organizations/{org}/users/{target}/role",
            json=body,
            headers=headers(http),
        ).status_code
        == 422
    )
    with Session(engine) as db:
        assert db.get(Membership, (target, org)).role == str(Role.SOC_ANALYST)


def test_limited_user_cannot_escalate_and_audit_correlates(lab):
    http, _, engine, uid, org, _, target, *_ = lab
    login(http)
    response = http.put(
        f"/api/v1/organizations/{org}/users/{target}/role",
        json={"role": "Administrator"},
        headers=headers(http),
    )
    assert response.status_code == 403
    with Session(engine) as db:
        event = db.scalar(
            select(AuditLog).where(
                AuditLog.correlation_id == UUID(response.headers["x-request-id"])
            )
        )
        assert event.actor_id == str(uid) and event.resource_id == target
        assert (
            event.organization_id == org
            and event.details["permission"] == "roles:manage"
        )
        assert event.result == "denied" and http.cookies.get(SESSION) not in str(
            event.details
        )


def test_readonly_management_surfaces(lab):
    from autosoc.security.internal import provision_service

    http, _, engine, uid, org, other, _, _, _, _ = lab
    set_role(engine, uid, Role.ADMINISTRATOR)
    with Session(engine) as db, db.begin():
        provision_service(
            db,
            TokenIdentity(
                IDENTITY.issuer, "projection-service", "service", frozenset()
            ),
            org,
            {"cases:read"},
            frozenset({"service"}),
            uuid4(),
        )
    login(http)
    assert http.get("/api/v1/system/status").status_code == 200
    assert http.get("/api/v1/organizations").json()["total"] == 1
    assert http.get(f"/api/v1/organizations/{other}").status_code == 404
    users = http.get(f"/api/v1/organizations/{org}/users")
    services = http.get(f"/api/v1/organizations/{org}/services")
    assert users.status_code == services.status_code == 200
    assert users.json()["total"] >= 2 and services.json()["total"] == 1
    user = users.json()["items"][0]
    service = services.json()["items"][0]
    assert set(user) == {"id", "active", "role", "created_at"}
    assert set(service) == {
        "id",
        "organization_id",
        "active",
        "permissions",
        "created_at",
    }
    assert {"issuer", "subject", "client_id", "secret", "token"}.isdisjoint(user)
    assert {"issuer", "subject", "client_id", "secret", "token"}.isdisjoint(service)
    user_detail = http.get(f"/api/v1/organizations/{org}/users/{user['id']}")
    service_detail = http.get(f"/api/v1/organizations/{org}/services/{service['id']}")
    assert user_detail.status_code == service_detail.status_code == 200
    assert set(user_detail.json()) == set(user)
    assert set(service_detail.json()) == set(service)
    assert service["permissions"] == ["cases:read"]
    for suffix in ("roles", "settings"):
        assert http.get(f"/api/v1/organizations/{org}/{suffix}").status_code == 200
    assert http.get(f"/api/v1/organizations/{org}/audit").status_code == 403
    set_role(engine, uid, Role.AUDITOR)
    assert http.get(f"/api/v1/organizations/{org}/audit").status_code == 200
    assert http.get(f"/api/v1/organizations/{org}/users").status_code == 403


def test_case_relationship_cannot_expose_foreign_alert(lab):
    http, _, engine, _, org, other, _, _, cases, alerts = lab
    with Session(engine) as db, db.begin():
        row = db.get(Incident, cases[org][0])
        # Free the unique reference in a disposable schema, then insert an inconsistent relation.
        db.delete(db.get(Incident, cases[other][0]))
        db.flush()
        row.alert_id = alerts[other][0]
    login(http)
    assert (
        http.get(f"/api/v1/organizations/{org}/cases/{cases[org][0]}").status_code
        == 404
    )
    assert http.get(f"/api/v1/organizations/{org}/cases").json()["total"] == 2


def test_concurrent_administrators_cannot_remove_each_other(lab):
    _, _, engine, uid, org, _, target, *_ = lab
    set_role(engine, uid, Role.ADMINISTRATOR)
    set_role(engine, target, Role.ADMINISTRATOR)

    def change(pair):
        actor_id, target_id = pair
        context = IdentityContext(
            actor_id, "human", org, IdentityState.ACTIVE, str(Role.ADMINISTRATOR)
        )
        try:
            with Session(engine.api_engine) as db, db.begin():
                change_role(db, context, org, target_id, None, uuid4())
            return 200
        except AuthorizationDenied:
            return 403

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(change, ((uid, target), (target, uid))))
    assert sorted(results) == [200, 403]
    with Session(engine.api_engine) as db:
        remaining = db.scalars(
            select(Membership).where(
                Membership.organization_id == org,
                Membership.role == str(Role.ADMINISTRATOR),
            )
        ).all()
        assert len(remaining) == 1


def test_unknown_permission_and_failed_resolution(lab, monkeypatch):
    http, _, engine, uid, org, *_ = lab
    context = IdentityContext(
        uid, "human", org, IdentityState.ACTIVE, str(Role.SOC_ANALYST)
    )
    with Session(engine) as db:
        actual = effective_permissions(db, context)
        with pytest.raises(AuthorizationDenied):
            require(actual, "unknown:operation")
    login(http)
    import autosoc.security.operational as operational
    from sqlalchemy.exc import OperationalError

    def unavailable(*args):
        raise OperationalError("sanitized", {}, Exception("private diagnostic"))

    monkeypatch.setattr(operational, "effective_permissions", unavailable)
    response = http.get(f"/api/v1/organizations/{org}/cases")
    assert response.status_code == 503 and "private" not in response.text


def test_service_operations_and_revocation(lab):
    import json
    import time
    import jwt
    from cryptography.hazmat.primitives.asymmetric import rsa
    from autosoc.security.internal import provision_service, disable_identity
    from autosoc.persistence.models import ServiceIdentity

    http, app, engine, _, org, other, target, _, cases, _ = lab
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(private.public_key()))
    public.update(kid="rbac-key", use="sig", alg="RS256")
    app.state.oidc_verifier._fetch = lambda url: (
        {"issuer": IDENTITY.issuer, "jwks_uri": IDENTITY.issuer + "/keys"}
        if url.endswith("openid-configuration")
        else {"keys": [public]}
    )
    token = jwt.encode(
        dict(
            iss=IDENTITY.issuer,
            sub="worker",
            azp="service",
            typ="Bearer",
            aud="api",
            iat=int(time.time()),
            exp=int(time.time()) + 120,
            realm_access={"roles": ["Administrator"]},
            organization_id=str(other),
        ),
        private,
        algorithm="RS256",
        headers={"kid": "rbac-key"},
    )
    h = {"Authorization": "Bearer " + token}
    with Session(engine) as db, db.begin():
        sid = provision_service(
            db,
            TokenIdentity(IDENTITY.issuer, "worker", "service", frozenset()),
            org,
            {"cases:read"},
            frozenset({"service"}),
            uuid4(),
        )
    endpoint = f"/api/v1/organizations/{org}"
    assert http.get(endpoint + "/cases", headers=h).status_code == 200
    assert http.get(endpoint + "/alerts", headers=h).status_code == 403
    for resource in ("users", "services", "roles", "audit", "settings"):
        assert http.get(endpoint + "/" + resource, headers=h).status_code == 403
    assert (
        http.put(
            endpoint + f"/users/{target}/role",
            json={"role": "Administrator"},
            headers=h,
        ).status_code
        == 403
    )
    assert (
        http.get(f"/api/v1/organizations/{other}/cases", headers=h).status_code == 404
    )
    with Session(engine) as db, db.begin():
        db.get(ServiceIdentity, sid).permissions = []
    assert http.get(endpoint + "/cases", headers=h).status_code == 403
    with Session(engine) as db, db.begin():
        disable_identity(db, sid, "service", uuid4())
    assert http.get(endpoint + "/cases", headers=h).status_code == 401


def test_cursor_scope_expiry_and_disabled_account(lab, monkeypatch):
    import cryptography.fernet
    from autosoc.security.internal import disable_identity

    http, _, engine, uid, org, *_ = lab
    login(http)
    base = f"/api/v1/organizations/{org}/cases"
    cursor = http.get(base, params={"limit": 1}).json()["next_cursor"]
    assert (
        http.get(base, params={"limit": 1, "cursor": cursor, "q": "open"}).status_code
        == 422
    )
    now = cryptography.fernet.time.time()
    with monkeypatch.context() as patch:
        patch.setattr(cryptography.fernet.time, "time", lambda: now + 301)
        assert http.get(base, params={"limit": 1, "cursor": cursor}).status_code == 422
    with Session(engine) as db, db.begin():
        disable_identity(db, uid, "human", uuid4())
    assert http.get(base).status_code == 401


def test_cursor_cannot_be_reused_by_another_actor_in_same_organization(lab):
    http, app, engine, _, org, *_ = lab
    login(http)
    base = f"/api/v1/organizations/{org}/cases"
    cursor = http.get(base, params={"limit": 1}).json()["next_cursor"]
    with Session(engine.api_engine) as db, db.begin():
        token, _ = app.state.session_manager.create(
            db, TokenIdentity(IDENTITY.issuer, "target", "bff", frozenset()), uuid4()
        )
    with TestClient(app, base_url="https://testserver") as other_actor:
        other_actor.cookies.set(SESSION, token, domain="testserver.local", path="/")
        response = other_actor.get(base, params={"limit": 1, "cursor": cursor})
    assert response.status_code == 422
    assert response.json()["detail"] == "Invalid request"


def test_human_bearer_identity_does_not_authorize_bff_operations(lab):
    import json
    import time
    import jwt
    from cryptography.hazmat.primitives.asymmetric import rsa

    http, app, _, _, org, *_ = lab
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(private.public_key()))
    public.update(kid="human-bearer-key", use="sig", alg="RS256")
    app.state.oidc_verifier._fetch = lambda url: (
        {"issuer": IDENTITY.issuer, "jwks_uri": IDENTITY.issuer + "/keys"}
        if url.endswith("openid-configuration")
        else {"keys": [public]}
    )
    token = jwt.encode(
        dict(
            iss=IDENTITY.issuer,
            sub=IDENTITY.subject,
            azp="bff",
            typ="Bearer",
            aud="api",
            iat=int(time.time()),
            exp=int(time.time()) + 120,
        ),
        private,
        algorithm="RS256",
        headers={"kid": "human-bearer-key"},
    )
    bearer = {"Authorization": "Bearer " + token}
    assert http.get("/api/v1/auth/me", headers=bearer).status_code == 200
    operation = http.get(f"/api/v1/organizations/{org}/cases", headers=bearer)
    assert operation.status_code == 401
    assert "items" not in operation.json()


def test_sql_injection_filters_are_literal_and_remain_organization_scoped(lab):
    http, _, _, _, org, *_ = lab
    login(http)
    cases = f"/api/v1/organizations/{org}/cases"
    alerts = f"/api/v1/organizations/{org}/alerts"
    assert http.get(cases).json()["total"] == 3
    assert http.get(alerts).json()["total"] == 3
    injection = "' OR 1=1 --"
    case_query = http.get(cases, params={"q": injection})
    case_status = http.get(cases, params={"status": injection})
    alert_query = http.get(alerts, params={"q": injection})
    assert (
        case_query.status_code
        == case_status.status_code
        == alert_query.status_code
        == 200
    )
    assert (
        case_query.json()["total"]
        == case_status.json()["total"]
        == alert_query.json()["total"]
        == 0
    )
    assert (
        case_query.json()["items"]
        == case_status.json()["items"]
        == alert_query.json()["items"]
        == []
    )


def test_all_operational_routes_have_explicit_permissions(lab):
    _, app, *_ = lab
    from fastapi.routing import APIRoute

    def walk(routes):
        for route in routes:
            included = getattr(route, "original_router", None)
            if included is not None:
                yield from walk(included.routes)
            else:
                yield route

    routes = [
        r
        for r in walk(app.routes)
        if isinstance(r, APIRoute)
        and (
            r.path.startswith("/api/v1/organizations")
            or r.path in {"/api/v1/system/status", "/api/v1/events"}
        )
    ]
    schema_paths = {
        path
        for path in app.openapi()["paths"]
        if path.startswith("/api/v1/organizations")
        or path in {"/api/v1/system/status", "/api/v1/events"}
    }
    assert {r.path for r in routes} == schema_paths

    assert routes
    for route in routes:
        assert any(
            getattr(d.call, "required_permission", None)
            for d in route.dependant.dependencies
        )
    ingest = next(route for route in routes if route.path == "/api/v1/events")
    permission = next(
        d.call
        for d in ingest.dependant.dependencies
        if getattr(d.call, "required_permission", None)
    )
    assert permission.required_permission == "alerts:ingest"
    assert permission.service_only and not permission.human_only
    operation = app.openapi()["paths"]["/api/v1/events"]["post"]
    assert operation["security"] == [{"HTTPBearer": []}]
    assert "application/json" in operation["responses"]["202"]["content"]
    for status in ("401", "403", "404", "409", "413", "422", "429", "503"):
        assert "application/problem+json" in operation["responses"][status]["content"]
    assert operation["responses"]["413"]["content"]["application/problem+json"][
        "schema"
    ]["$ref"] == ("#/components/schemas/ProblemResponse")


@pytest.mark.parametrize(
    "origin,csrf",
    [
        ("https://evil.test", "correct"),
        ("", "correct"),
        ("https://testserver", "wrong"),
        ("https://testserver", ""),
    ],
)
def test_role_changes_require_origin_and_csrf(lab, origin, csrf):
    http, _, engine, uid, org, _, target, *_ = lab
    set_role(engine, uid, Role.ADMINISTRATOR)
    login(http)
    csrf = http.cookies.get(CSRF) if csrf == "correct" else csrf
    response = http.put(
        f"/api/v1/organizations/{org}/users/{target}/role",
        json={"role": "Administrator"},
        headers={"Origin": origin, "X-CSRF-Token": csrf},
    )
    assert response.status_code == 403
    with Session(engine) as db:
        assert db.get(Membership, (target, org)).role == str(Role.SOC_ANALYST)


def test_role_assignment_and_audit_rollback_together(lab):
    _, _, engine, uid, org, _, target, *_ = lab
    set_role(engine, uid, Role.ADMINISTRATOR)
    correlation = uuid4()
    with pytest.raises(RuntimeError), Session(engine.api_engine) as db, db.begin():
        context = IdentityContext(
            uid, "human", org, IdentityState.ACTIVE, str(Role.ADMINISTRATOR)
        )
        change_role(db, context, org, target, str(Role.AUDITOR), correlation)
        raise RuntimeError("simulated transaction failure")
    with Session(engine.api_engine) as db:
        assert db.get(Membership, (target, org)).role == str(Role.SOC_ANALYST)
        assert (
            db.scalar(select(AuditLog.id).where(AuditLog.correlation_id == correlation))
            is None
        )


def test_deactivation_and_role_revocation_share_admin_invariant(lab):
    from autosoc.security.internal import disable_identity, LocalAccessDenied

    _, _, engine, uid, org, _, target, *_ = lab
    set_role(engine, uid, Role.ADMINISTRATOR)
    set_role(engine, target, Role.ADMINISTRATOR)

    def run(mode):
        try:
            with (
                Session(
                    engine.bootstrap_engine if mode == "disable" else engine.api_engine
                ) as db,
                db.begin(),
            ):
                if mode == "disable":
                    disable_identity(db, target, "human", uuid4())
                else:
                    actor = IdentityContext(
                        target,
                        "human",
                        org,
                        IdentityState.ACTIVE,
                        str(Role.ADMINISTRATOR),
                    )
                    change_role(db, actor, org, uid, None, uuid4())
            return True
        except (LocalAccessDenied, AuthorizationDenied):
            return False

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(run, ("disable", "revoke")))
    assert sorted(results) == [False, True]
    with Session(engine) as db:
        admins = db.scalars(
            select(User)
            .join(Membership)
            .where(
                Membership.organization_id == org,
                Membership.role == str(Role.ADMINISTRATOR),
                User.active.is_(True),
            )
        ).all()
        assert len(admins) == 1
