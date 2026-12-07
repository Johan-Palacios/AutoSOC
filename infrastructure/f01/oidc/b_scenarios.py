"""F01-B real Keycloak-to-API ingestion scenario used by the existing A.3 harness."""
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor
import json
from math import ceil
from time import perf_counter, sleep
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import HTTPSHandler, Request, build_opener
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from autosoc.persistence.models import (
    AuditLog,
    DurableEffect,
    DurableJob,
    IngestReceipt,
    Incident,
    OutboxEvent,
    SecurityAlert,
)
from verify import ISSUER, request

FIXTURE_PATH = Path(__file__).resolve().parents[1] / "fixtures" / "alert_created_v1.json"
EVENT_FIXTURE = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))


def scenarios(opener, context, credentials, service_token, service_id, org, foreign_org, human_token,
              cli, engine, worker_drain, restart_api, worker_abandon, restart_postgres):
    base = "https://localhost:58001"
    anonymous = build_opener(HTTPSHandler(context=context))
    prior_work = worker_drain(100)
    assert prior_work["database_role"] == "autosoc_f01_worker"
    results = {"preexisting_jobs_drained": prior_work["processed"]}
    source_id = uuid4()
    cli(["register-source", "--organization", str(org), "--service", str(service_id),
         "--source", str(source_id), "--kind", "synthetic"])

    def event(*, organization=org, source=source_id, external="real-keycloak-001", severity="CRITICAL"):
        payload = json.loads(json.dumps(EVENT_FIXTURE))
        now = datetime.now(timezone.utc).isoformat()
        payload.update(event_id=str(uuid4()), occurred_at=now, received_at=now,
                       organization_id=str(organization), correlation_id=str(uuid4()))
        payload["source"].update(id=str(source), external_id=external)
        payload["payload"].update(alert_id=str(uuid4()), normalized_severity=severity)
        return payload

    def send(payload, *, token=service_token, key="real-keycloak-idempotency", agent=opener):
        headers = {"Content-Type": "application/json", "Idempotency-Key": key}
        if token:
            headers["Authorization"] = "Bearer " + token
        req = Request(base + "/api/v1/events", method="POST",
                      data=json.dumps(payload).encode(), headers=headers)
        try:
            with agent.open(req, timeout=20) as response:
                return response.status, response.read().decode(), response.headers
        except HTTPError as error:
            return error.code, error.read().decode(), error.headers

    body = event()
    status, accepted_body, _ = send(body)
    assert status == 202
    receipt = json.loads(accepted_body)
    alert_id = receipt["id"]
    assert receipt["state"] == "accepted" and "access_token" not in accepted_body
    results.update({"service_client_credentials_ingest": status,
                    "alert_id": alert_id, "request_id": receipt["request_id"],
                    "fixture": FIXTURE_PATH.name})

    replay = send(body)
    assert replay[0] == 202 and replay[2].get("Idempotent-Replay") == "true"
    assert json.loads(replay[1])["id"] == alert_id
    results["identical_replay"] = replay[0]

    changed = json.loads(json.dumps(body))
    changed["payload"]["title"] = "Changed content"
    results["conflicting_replay"] = send(changed)[0]
    results["anonymous"] = send(event(), token=None, key="anonymous", agent=anonymous)[0]
    results["human_bearer"] = send(event(), token=human_token, key="human-bearer")[0]
    results["cross_organization_ingest"] = send(
        event(organization=foreign_org), key="cross-org")[0]
    results["source_impersonation"] = send(
        event(source=uuid4()), key="unregistered-source")[0]
    results["api_restart_session"] = request(opener, base + "/api/v1/auth/session")[0]
    restart_api()
    results["session_after_api_restart"] = request(opener, base + "/api/v1/auth/session")[0]

    restart_postgres()
    results["session_after_postgres_restart"] = request(opener, base + "/api/v1/auth/session")[0]
    with Session(engine) as db:
        persisted = db.scalar(select(IngestReceipt).where(IngestReceipt.alert_id == alert_id))
        assert persisted is not None
        case_id = persisted.case_id
        pending_job = db.scalar(select(DurableJob).join(
            OutboxEvent, DurableJob.event_id == OutboxEvent.id).where(
                OutboxEvent.aggregate_id == case_id))
        assert pending_job is not None and pending_job.state == "pending"
        job_id = pending_job.id
    results["pending_job_survived_postgres_restart"] = True

    token_response = request(opener, ISSUER + "/protocol/openid-connect/token", {
        "grant_type": "client_credentials", "client_id": "autosoc-wrong",
        "client_secret": credentials["wrong_secret"]})
    assert token_response[0] == 200
    wrong_token = json.loads(token_response[1])["access_token"]
    results["wrong_audience"] = send(event(), token=wrong_token, key="wrong-audience")[0]

    abandoned = worker_abandon()
    assert abandoned["claimed"] is True and abandoned["job_id"] == str(job_id)
    results["worker_terminated_after_claim"] = True
    sleep(abandoned["lease_seconds"] + 0.25)
    worker_result = worker_drain(100)
    assert worker_result["database_role"] == "autosoc_f01_worker"
    assert worker_result["processed"] >= 1
    results["restricted_worker"] = worker_result["database_role"]
    results["abandoned_job_recovered"] = True

    case_id = None
    with Session(engine) as db:
        row = db.scalar(select(IngestReceipt).where(IngestReceipt.alert_id == alert_id))
        assert row is not None
        case_id = row.case_id
        case = db.get(Incident, case_id)
        assert case.processing_state == "processed"
        alert = db.get(SecurityAlert, alert_id)
        assert alert.original_severity == alert.effective_severity == "CRITICAL"
        assert alert.priority == "P0" and alert.suggested_severity is None
        assert db.scalar(select(func.count()).select_from(DurableEffect).where(
            DurableEffect.event_id.in_(select(DurableJob.event_id)))) >= 1
        events = db.scalars(select(AuditLog).where(AuditLog.organization_id == org)).all()
        assert any(item.action == "alert.ingested" and item.actor_id == str(service_id)
                   and item.actor_type == "service" for item in events)
        assert any(item.action == "alert.duplicate" and item.actor_id == str(service_id)
                   for item in events)
        audit_text = str([(item.actor_id, item.action, item.reason, item.details) for item in events])
        assert all(secret not in audit_text for secret in
                   (service_token, human_token, credentials["service_secret"], credentials["password"]))
    results["case_id"] = str(case_id)
    read_status, read_body = request(opener, base + f"/api/v1/organizations/{org}/cases/{case_id}")
    assert read_status == 200
    case_view = json.loads(read_body)
    assert case_view["processing_state"] == "processed"
    assert case_view["original_severity"] == case_view["effective_severity"] == "CRITICAL"
    results["human_bff_case_read"] = read_status
    results["cross_organization_case_read"] = request(
        opener, base + f"/api/v1/organizations/{foreign_org}/cases/{case_id}")[0]

    def submit_benchmark(index):
        payload = event(external=f"benchmark-{index:03d}", severity="HIGH")
        started = perf_counter()
        status, _body, headers = send(payload, key=f"f01b-benchmark-{index:03d}")
        return status, perf_counter() - started, headers.get("Idempotent-Replay") == "true"

    started = perf_counter()
    with ThreadPoolExecutor(max_workers=10) as pool:
        measured = list(pool.map(submit_benchmark, range(100)))
    duration = perf_counter() - started
    statuses = [item[0] for item in measured]
    latencies = sorted(item[1] for item in measured)
    percentile = lambda fraction: round(latencies[max(0, ceil(fraction * len(latencies)) - 1)] * 1000, 2)
    benchmark = {"events": len(measured), "concurrency": 10, "accepted": statuses.count(202),
                 "duplicates": sum(item[2] for item in measured),
                 "failed": len(statuses) - statuses.count(202), "duration_seconds": round(duration, 3),
                 "throughput_per_second": round(statuses.count(202) / duration, 2),
                 "latency_ms_p50": percentile(0.50), "latency_ms_p95": percentile(0.95),
                 "latency_ms_p99": percentile(0.99)}
    assert benchmark["accepted"] == 100 and benchmark["failed"] == 0, benchmark
    results["performance"] = benchmark
    benchmark_worker = worker_drain(100)
    assert benchmark_worker["processed"] == 100
    results["benchmark_jobs_processed"] = benchmark_worker["processed"]

    cli(["revoke-source", "--organization", str(org), "--source", str(source_id)])
    results["revoked_source"] = send(event(external="revoked-source"), key="source-revoked")[0]
    cli(["disable", "--kind", "service", "--identity", str(service_id)])
    results["disabled_service"] = send(event(external="disabled-service"), key="service-disabled")[0]
    assert results["conflicting_replay"] == 409
    assert results["anonymous"] == results["human_bearer"] == results["wrong_audience"] == 401
    assert results["session_after_api_restart"] == 200 and results["api_restart_session"] == 200
    assert results["disabled_service"] == 401
    assert results["cross_organization_ingest"] == results["cross_organization_case_read"] == 404
    assert results["source_impersonation"] == results["revoked_source"] == 403
    return results
