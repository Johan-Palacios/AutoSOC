"""Transactional event-to-alert, case, outbox, job and receipt persistence."""

from dataclasses import dataclass
import hashlib
import json
from uuid import UUID, uuid4

from sqlalchemy import func, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from ..domain.events import EventEnvelope
from ..security.authorization import AuthorizationDenied
from ..security.internal import IdentityContext, lock_ingestion_resource
from .models import (
    DurableJob,
    IngestReceipt,
    IngestionSource,
    Incident,
    OutboxEvent,
    SecurityAlert,
    ServiceIdentity,
)


@dataclass(frozen=True)
class IngestResult:
    alert_id: UUID
    case_id: UUID
    duplicate: bool


def _canonical_hash(event: EventEnvelope) -> str:
    canonical = event.model_dump(mode="json", exclude={"received_at"})
    encoded = json.dumps(
        canonical, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode()
    return hashlib.sha256(encoded).hexdigest()


def ingest_event(
    session: Session, actor: IdentityContext, event: EventEnvelope, idempotency_key: str
) -> IngestResult:
    """Persist only an event from the active service and source registered for its organization."""
    if event.organization_id != actor.organization_id:
        raise AuthorizationDenied(404, "resource_not_visible", event.organization_id)

    # Advisory locks make revocation serialize with accept without granting the API
    # UPDATE rights needed by PostgreSQL row-locking clauses.
    lock_ingestion_resource(session, "service", actor.id)
    lock_ingestion_resource(session, "source", event.source.id)
    service = session.scalar(
        select(ServiceIdentity).where(
            ServiceIdentity.id == actor.id,
            ServiceIdentity.organization_id == actor.organization_id,
        )
    )
    if service is None or not service.active:
        raise AuthorizationDenied(403, "service_identity_inactive")
    source = session.scalar(
        select(IngestionSource).where(
            IngestionSource.id == event.source.id,
            IngestionSource.organization_id == actor.organization_id,
            IngestionSource.service_identity_id == actor.id,
            IngestionSource.kind == event.source.kind,
            IngestionSource.active.is_(True),
        )
    )
    if source is None:
        raise AuthorizationDenied(403, "source_not_authorized")

    content_hash = _canonical_hash(event)
    key_hash = hashlib.sha256(idempotency_key.encode("utf-8")).hexdigest()
    alert_id, case_id, receipt_id = uuid4(), uuid4(), uuid4()
    receipt = session.scalar(
        insert(IngestReceipt)
        .values(
            id=receipt_id,
            organization_id=actor.organization_id,
            source_id=source.id,
            external_id=event.source.external_id,
            idempotency_key_hash=key_hash,
            content_hash=content_hash,
            event_id=event.event_id,
            alert_id=alert_id,
            case_id=case_id,
            correlation_id=event.correlation_id,
        )
        .on_conflict_do_nothing()
        .returning(IngestReceipt.id)
    )

    if receipt is None:
        existing = session.scalar(
            select(IngestReceipt).where(
                or_(
                    (IngestReceipt.organization_id == actor.organization_id)
                    & (IngestReceipt.source_id == source.id)
                    & (IngestReceipt.external_id == event.source.external_id),
                    (IngestReceipt.organization_id == actor.organization_id)
                    & (IngestReceipt.source_id == source.id)
                    & (IngestReceipt.idempotency_key_hash == key_hash),
                    IngestReceipt.event_id == event.event_id,
                )
            )
        )
        if (
            existing is None
            or existing.organization_id != actor.organization_id
            or existing.source_id != source.id
            or existing.external_id != event.source.external_id
            or existing.idempotency_key_hash != key_hash
            or existing.content_hash != content_hash
            or existing.event_id != event.event_id
        ):
            raise AuthorizationDenied(409, "idempotency_conflict")
        return IngestResult(existing.alert_id, existing.case_id, True)

    severity = event.payload.normalized_severity
    # A CRITICAL event cannot be lowered by a connector's priority field.
    priority = "P0" if severity == "CRITICAL" else event.priority
    source_key = f"f01b:{source.id}:{hashlib.sha256(event.source.external_id.encode()).hexdigest()}"
    session.add(
        SecurityAlert(
            id=alert_id,
            organization_id=actor.organization_id,
            source_id=source_key,
            payload_hash=content_hash,
            original_severity=severity,
            effective_severity=severity,
            suggested_severity=None,
            human_review_state="pending",
            priority=priority,
            correlation_id=event.correlation_id,
            source_event=event.model_dump(mode="json"),
        )
    )
    session.flush()
    session.add(
        Incident(
            id=case_id,
            organization_id=actor.organization_id,
            alert_id=alert_id,
            status="open",
            processing_state="pending",
        )
    )
    session.flush()
    outbox_id = uuid4()
    session.execute(
        insert(OutboxEvent).values(
            id=outbox_id,
            organization_id=actor.organization_id,
            aggregate_id=case_id,
            event_type="incident.created",
            correlation_id=event.correlation_id,
            payload={
                "schema_version": "1.0",
                "event_id": str(event.event_id),
                "alert_id": str(alert_id),
                "case_id": str(case_id),
            },
            created_at=func.now(),
        )
    )
    session.execute(
        insert(DurableJob).values(
            id=uuid4(),
            event_id=outbox_id,
            state="pending",
            attempts=0,
            due_at=func.now(),
        )
    )
    session.flush()
    return IngestResult(alert_id, case_id, False)
