"""Transactional synthetic alert and leased outbox processing."""
import hashlib
import json
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from .models import AuditLog, DurableJob, Incident, OutboxEvent, SecurityAlert


class IdempotencyConflict(Exception):
    pass


def audit(session: Session, organization: UUID, actor: str, action: str, resource: UUID,
          correlation: UUID, result: str = "success", reason: str | None = None, actor_type: str = "service") -> None:
    session.execute(insert(AuditLog.__table__).values(id=uuid4(), actor_id=actor, actor_type=actor_type, organization_id=organization,
                         action=action, resource_id=resource, result=result,
                         correlation_id=correlation, reason=reason))


def ingest(session: Session, organization: UUID, source_id: str, severity: str,
           priority: str, correlation: UUID, actor: str) -> tuple[UUID, bool]:
    digest = hashlib.sha256(json.dumps({"severity": severity, "priority": priority},
                                       sort_keys=True).encode()).hexdigest()
    alert_id = uuid4()
    inserted = session.scalar(insert(SecurityAlert).values(
        id=alert_id, organization_id=organization, source_id=source_id, payload_hash=digest,
        original_severity=severity, effective_severity=severity, priority=priority, correlation_id=correlation,
    ).on_conflict_do_nothing(index_elements=["organization_id", "source_id"]).returning(SecurityAlert.id))
    if inserted is None:
        existing = session.scalar(select(SecurityAlert).where(
            SecurityAlert.organization_id == organization, SecurityAlert.source_id == source_id))
        if existing.payload_hash != digest:
            raise IdempotencyConflict()
        return existing.id, False
    incident_id, event_id = uuid4(), uuid4()
    session.add(Incident(id=incident_id, organization_id=organization, alert_id=alert_id, status="open"))
    session.add(OutboxEvent(id=event_id, organization_id=organization, aggregate_id=incident_id,
                            event_type="incident.created", correlation_id=correlation,
                            payload={"incident_id": str(incident_id), "schema_version": "1.0"}))
    session.flush()
    session.add(DurableJob(id=uuid4(), event_id=event_id, state="pending", attempts=0))
    audit(session, organization, actor, "alert.received", alert_id, correlation)
    audit(session, organization, actor, "incident.created", incident_id, correlation)
    return alert_id, True


def claim(session: Session, lease_seconds: int = 60) -> tuple[UUID, UUID] | None:
    now = datetime.now(timezone.utc)
    job = session.scalar(select(DurableJob).where(
        ((DurableJob.state == "pending") & (DurableJob.due_at <= now)) |
        ((DurableJob.state == "leased") & (DurableJob.lease_until <= now))
    ).order_by(DurableJob.due_at, DurableJob.id).with_for_update(skip_locked=True).limit(1))
    if job is None:
        return None
    if job.attempts >= 3:
        event = session.get(OutboxEvent, job.event_id)
        job.state = "failed"
        job.last_error = "lease_expired"
        job.lease_token = None
        job.lease_until = None
        audit(session, event.organization_id, "worker", "job.failed", job.id,
              event.correlation_id, "failure", "lease_expired")
        return None
    token = uuid4()
    job.state, job.lease_token, job.lease_until = "leased", token, now + timedelta(seconds=lease_seconds)
    job.attempts += 1
    return job.id, token


def finish(session: Session, job_id: UUID, token: UUID, *, error: str | None = None,
           retryable: bool = False, max_attempts: int = 3) -> bool:
    job = session.scalar(select(DurableJob).where(DurableJob.id == job_id).with_for_update())
    now = datetime.now(timezone.utc)
    if job is None or job.state != "leased" or job.lease_token != token or job.lease_until <= now:
        return False
    event = session.get(OutboxEvent, job.event_id)
    if error and retryable and job.attempts < max_attempts:
        job.state = "pending"
        job.due_at = now + timedelta(seconds=min(60, 2 ** job.attempts))
    else:
        job.state = "failed" if error else "done"
    job.last_error, job.lease_token, job.lease_until = error, None, None
    audit(session, event.organization_id, "worker", "job." + job.state, job.id,
          event.correlation_id, "failure" if error else "success", error)
    return True
