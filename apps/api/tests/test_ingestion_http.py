"""Real PostgreSQL, restricted API role and HTTP acceptance for F01 ingestion."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import json
import os
import time
from uuid import UUID, uuid4

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from cryptography.fernet import Fernet
from sqlalchemy import create_engine, func, select, text
from sqlalchemy.orm import Session

from autosoc.config import Settings
from autosoc.main import create_app
from autosoc.persistence.models import (
    AuditLog,
    DurableEffect,
    DurableJob,
    IngestReceipt,
    Incident,
    OutboxEvent,
    SecurityAlert,
)
from autosoc.persistence.work import ingest
from autosoc.security.internal import (
    provision_ingestion_source,
    provision_service,
    provision_user,
)
from autosoc.security.limits import IngestRateLimiter
from autosoc.security.oidc import TokenIdentity
from test_postgres import db as db
from test_sessions_http import IDENTITY, login

pytestmark = pytest.mark.skipif(
    not os.getenv("AUTOSOC_TEST_DATABASE_URL"),
    reason="dedicated PostgreSQL URL is required",
)


@pytest.fixture
def ingestion_web(db, tmp_path):
    engine, org = db
    secret, key = tmp_path / "client-secret", tmp_path / "session-key"
    secret.write_text("test-only-client-secret-value-never-logged")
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
    app.state.bff.exchange = lambda *_args: IDENTITY
    with Session(engine) as session:
        human_id = provision_user(
            session, IDENTITY, org, "SOC Analyst", frozenset({"bff"}), uuid4()
        )
        session.commit()
    with TestClient(app, base_url="https://testserver") as http:
        yield http, app, engine, org, human_id


def service_lab(ingestion_web):
    http, app, engine, org, human_id = ingestion_web
    source_id = uuid4()
    service_identity = TokenIdentity(
        IDENTITY.issuer, "ingest-service", "service", frozenset()
    )
    with Session(engine.bootstrap_engine) as session, session.begin():
        service_id = provision_service(
            session,
            service_identity,
            org,
            {"alerts:ingest"},
            frozenset({"service"}),
            uuid4(),
        )
        provision_ingestion_source(
            session, source_id, org, service_id, "synthetic", uuid4()
        )

    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(private.public_key()))
    public.update(kid="ingestion-key", use="sig", alg="RS256")
    app.state.oidc_verifier._fetch = lambda url: (
        {"issuer": IDENTITY.issuer, "jwks_uri": IDENTITY.issuer + "/keys"}
        if url.endswith("openid-configuration")
        else {"keys": [public]}
    )
    now = int(time.time())
    claims = {
        "iss": IDENTITY.issuer,
        "sub": "ingest-service",
        "azp": "service",
        "typ": "Bearer",
        "aud": "api",
        "exp": now + 300,
        "iat": now,
    }
    token = jwt.encode(
        claims, private, algorithm="RS256", headers={"kid": "ingestion-key"}
    )
    return http, app, engine, org, service_id, source_id, token, private, human_id


def event(org, source_id, **changes):
    now = datetime.now(timezone.utc).isoformat()
    value = {
        "event_id": str(uuid4()),
        "type": "alert.created",
        "schema_version": "1.0",
        "occurred_at": now,
        "received_at": now,
        "organization_id": str(org),
        "source": {
            "id": str(source_id),
            "kind": "synthetic",
            "external_id": "fixture-001",
        },
        "correlation_id": str(uuid4()),
        "priority": "P3",
        "payload": {
            "alert_id": str(uuid4()),
            "source_rule_id": "SYN-001",
            "source_level": 12,
            "normalized_severity": "CRITICAL",
            "title": "Synthetic critical event",
            "references": [],
        },
        "evidence_refs": [],
    }
    value.update(changes)
    return value


def post(http, token, body, key="fixture-key"):
    return http.post(
        "/api/v1/events",
        json=body,
        headers={"Authorization": "Bearer " + token, "Idempotency-Key": key},
    )


def test_service_ingest_is_atomic_idempotent_and_readable(ingestion_web):
    http, _, engine, org, _, source_id, token, _, _ = service_lab(ingestion_web)
    body = event(org, source_id)
    first = post(http, token, body)
    assert first.status_code == 202
    assert first.json()["state"] == "accepted"
    alert_id = UUID(first.json()["id"])
    replay = post(http, token, body)
    assert replay.status_code == 202 and replay.headers["idempotent-replay"] == "true"
    assert replay.json()["id"] == str(alert_id)

    with Session(engine) as session:
        alert = session.get(SecurityAlert, alert_id)
        case = session.scalar(select(Incident).where(Incident.alert_id == alert_id))
        assert alert.original_severity == alert.effective_severity == "CRITICAL"
        assert (
            alert.suggested_severity is None and alert.human_review_state == "pending"
        )
        assert alert.priority == "P0" and case.processing_state == "pending"
        assert session.scalar(select(func.count()).select_from(IngestReceipt)) == 1
        assert session.scalar(select(func.count()).select_from(OutboxEvent)) == 1
        assert session.scalar(select(func.count()).select_from(DurableJob)) == 1
        assert (
            session.scalar(
                select(func.count())
                .select_from(AuditLog)
                .where(AuditLog.action == "alert.duplicate")
            )
            == 1
        )
        case_id = case.id

    login(http)
    alert_response = http.get(f"/api/v1/organizations/{org}/alerts/{alert_id}")
    assert alert_response.status_code == 200
    assert alert_response.json()["source"]["external_id"] == "fixture-001"
    assert alert_response.json()["evidence_refs"] == []
    case_response = http.get(f"/api/v1/organizations/{org}/cases/{case_id}")
    assert case_response.status_code == 200
    assert case_response.json()["processing_state"] == "pending"


def test_conflict_anonymous_human_and_cross_organization_are_denied(ingestion_web):
    http, _, _, org, _, source_id, token, private, _ = service_lab(ingestion_web)
    body = event(org, source_id)
    assert post(http, token, body).status_code == 202
    changed = json.loads(json.dumps(body))
    changed["payload"]["title"] = "Different event under same idempotency key"
    response = post(http, token, changed)
    assert response.status_code == 409
    assert "Different event" not in response.text

    assert (
        http.post(
            "/api/v1/events", json=body, headers={"Idempotency-Key": "anonymous"}
        ).status_code
        == 401
    )
    human = jwt.encode(
        {
            "iss": IDENTITY.issuer,
            "sub": "human-sub",
            "azp": "bff",
            "typ": "Bearer",
            "aud": "api",
            "exp": int(time.time()) + 60,
            "iat": int(time.time()),
        },
        private,
        algorithm="RS256",
        headers={"kid": "ingestion-key"},
    )
    assert post(http, human, body, "human-attempt").status_code == 401
    other_org = json.loads(json.dumps(body))
    other_org["organization_id"] = str(uuid4())
    assert post(http, token, other_org, "cross-org").status_code == 404
    unknown_source = json.loads(json.dumps(body))
    unknown_source["source"]["id"] = str(uuid4())
    assert post(http, token, unknown_source, "unknown-source").status_code == 403


def test_validation_and_request_body_limit(ingestion_web):
    http, _, _, org, _, source_id, token, _, _ = service_lab(ingestion_web)
    malformed = event(org, source_id)
    malformed["unapproved"] = "value"
    assert post(http, token, malformed).status_code == 422
    oversized = {"padding": "x" * 70000}
    assert post(http, token, oversized, "large-body").status_code == 413


def test_service_rate_limit_is_bounded_and_audited(ingestion_web):
    _, app, engine, *_ = ingestion_web
    app.state.ingest_limiter = IngestRateLimiter(rate_per_second=0.5, burst=1)
    http, app, engine, org, _, source_id, token, _, _ = service_lab(ingestion_web)
    body = event(org, source_id)
    assert post(http, token, body, "limited-first").status_code == 202
    limited = post(http, token, event(org, source_id), "limited-second")
    assert limited.status_code == 429
    assert int(limited.headers["retry-after"]) >= 1
    assert "fixture-key" not in limited.text and "access_token" not in limited.text
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(SecurityAlert)) == 1
        assert (
            session.scalar(
                select(func.count())
                .select_from(AuditLog)
                .where(
                    AuditLog.reason == "ingest_rate_limit", AuditLog.result == "denied"
                )
            )
            == 1
        )


def test_concurrent_http_replay_creates_one_alert_case_job_and_effect(ingestion_web):
    http, _, engine, org, _, source_id, token, _, _ = service_lab(ingestion_web)
    body = event(org, source_id)

    def send(_):
        return post(http, token, body, "concurrent-key")

    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(send, range(2)))
    assert {response.status_code for response in responses} == {202}
    assert len({response.json()["id"] for response in responses}) == 1
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(SecurityAlert)) == 1
        assert session.scalar(select(func.count()).select_from(Incident)) == 1
        assert session.scalar(select(func.count()).select_from(OutboxEvent)) == 1
        assert session.scalar(select(func.count()).select_from(DurableJob)) == 1


def test_worker_executes_idempotent_effect_with_restricted_role(ingestion_web):
    _, _, engine, org, *_ = service_lab(ingestion_web)
    with Session(engine) as session, session.begin():
        alert_id, inserted = ingest(
            session, org, "worker-fixture", "CRITICAL", "P0", uuid4(), "test"
        )
        assert inserted
        case_id = session.scalar(
            select(Incident.id).where(Incident.alert_id == alert_id)
        )

    from autosoc.worker import run_once

    assert run_once(engine.worker_engine)
    assert not run_once(engine.worker_engine)
    with Session(engine) as session:
        case = session.get(Incident, case_id)
        assert case.processing_state == "processed"
        assert session.scalar(select(func.count()).select_from(DurableEffect)) == 1
        assert session.scalar(select(DurableJob.state)) == "done"
    with Session(engine.worker_engine) as worker:
        assert worker.scalar(text("SELECT session_user")) == "autosoc_f01_worker"
        if worker.scalar(text("SELECT to_regclass('alembic_version')")) is not None:
            assert (
                worker.scalar(
                    text(
                        "SELECT has_table_privilege(current_user,'alembic_version','SELECT') AND "
                        "NOT has_table_privilege(current_user,'alembic_version','UPDATE')"
                    )
                )
                is True
            )


def test_worker_rejects_expired_fencing_token(ingestion_web):
    _, _, engine, org, *_ = service_lab(ingestion_web)
    with Session(engine) as session, session.begin():
        alert_id, _ = ingest(
            session, org, "worker-fence", "HIGH", "P1", uuid4(), "test"
        )
        case_id = session.scalar(
            select(Incident.id).where(Incident.alert_id == alert_id)
        )

    from autosoc.persistence.work import claim, execute_claim

    with Session(engine.worker_engine) as session, session.begin():
        old_claim = claim(session, lease_seconds=2)
        assert old_claim
    with Session(engine) as session, session.begin():
        session.get(DurableJob, old_claim[0]).lease_until = datetime.now(
            timezone.utc
        ) - timedelta(seconds=1)
    with Session(engine.worker_engine) as session, session.begin():
        new_claim = claim(session, lease_seconds=30)
        assert (
            new_claim and new_claim[0] == old_claim[0] and new_claim[1] != old_claim[1]
        )
    with Session(engine.worker_engine) as session, session.begin():
        assert not execute_claim(session, *old_claim)
        assert execute_claim(session, *new_claim)
    with Session(engine) as session:
        assert session.get(Incident, case_id).processing_state == "processed"
        assert session.scalar(select(func.count()).select_from(DurableEffect)) == 1


def test_worker_retries_transient_and_terminal_errors_do_not_block_other_jobs(
    ingestion_web,
):
    _, _, engine, org, *_ = service_lab(ingestion_web)
    with Session(engine) as session, session.begin():
        alerts = [
            ingest(
                session, org, "worker-state-" + str(n), "HIGH", "P1", uuid4(), "test"
            )[0]
            for n in range(3)
        ]
        cases = {
            alert: session.scalar(select(Incident.id).where(Incident.alert_id == alert))
            for alert in alerts
        }
        jobs = list(session.scalars(select(DurableJob).order_by(DurableJob.id)))
        for job in jobs:
            job.due_at = datetime.now(timezone.utc) + timedelta(hours=1)
        retry_job_id = jobs[0].id
        terminal_job_id = jobs[1].id
        other_job_id = jobs[2].id
        jobs[0].due_at = datetime.now(timezone.utc) - timedelta(seconds=1)

    from autosoc.persistence.work import TransientJobError, PermanentJobError
    from autosoc.worker import run_once

    def transient(_event):
        raise TransientJobError()

    assert run_once(engine.worker_engine, handler=transient)
    with Session(engine) as session, session.begin():
        retrying = session.get(DurableJob, retry_job_id)
        assert (
            retrying.state == "pending" and retrying.last_error == "handler_transient"
        )
        retrying.due_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    assert run_once(engine.worker_engine)
    with Session(engine) as session, session.begin():
        session.get(DurableJob, terminal_job_id).due_at = datetime.now(
            timezone.utc
        ) - timedelta(seconds=1)
    assert run_once(
        engine.worker_engine,
        handler=lambda _event: (_ for _ in ()).throw(PermanentJobError()),
    )
    with Session(engine) as session, session.begin():
        session.get(DurableJob, other_job_id).due_at = datetime.now(
            timezone.utc
        ) - timedelta(seconds=1)
    assert run_once(engine.worker_engine)
    with Session(engine) as session:
        assert {
            session.get(Incident, case_id).processing_state
            for case_id in cases.values()
        } == {"processed", "failed"}
        states = list(session.scalars(select(DurableJob.state)))
        assert states.count("done") == 2 and states.count("failed") == 1


def test_mandatory_audit_failure_rolls_back_http_ingestion(ingestion_web):
    http, _, engine, org, _, source_id, token, _, _ = service_lab(ingestion_web)
    options = engine.api_url.query.get("options", "")
    schema = options.split("search_path=", 1)[1].split()[0].strip('"')
    admin_url = engine.url.set(query={**engine.url.query, "options": options})
    coordinator = create_engine(admin_url)
    try:
        with coordinator.begin() as connection:
            connection.execute(
                text(f'REVOKE INSERT ON "{schema}"."audit_log" FROM autosoc_f01_api')
            )
        response = post(http, token, event(org, source_id), "audit-failure")
        assert response.status_code == 503
        with Session(engine) as session:
            assert session.scalar(select(func.count()).select_from(IngestReceipt)) == 0
            assert session.scalar(select(func.count()).select_from(SecurityAlert)) == 0
    finally:
        with coordinator.begin() as connection:
            connection.execute(
                text(f'GRANT INSERT ON "{schema}"."audit_log" TO autosoc_f01_api')
            )
        coordinator.dispose()
