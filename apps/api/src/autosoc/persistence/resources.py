"""Scoped SQL repositories; counts and relations use the same scope."""

from uuid import UUID

from sqlalchemy import String, cast, func, select

from .models import (
    AuditLog,
    IngestReceipt,
    IngestionSource,
    Incident,
    Membership,
    SecurityAlert,
    ServiceIdentity,
    User,
)
from ..security.authorization import AuthorizationDenied


def query_for(kind, org):
    model = {
        "alerts": SecurityAlert,
        "cases": Incident,
        "users": User,
        "services": ServiceIdentity,
        "audit": AuditLog,
    }[kind]
    if kind == "users":
        query = (
            select(model)
            .join(Membership, Membership.user_id == User.id)
            .where(Membership.organization_id == org)
        )
    elif kind == "cases":
        query = (
            select(model)
            .join(
                SecurityAlert,
                (Incident.alert_id == SecurityAlert.id)
                & (Incident.organization_id == SecurityAlert.organization_id),
            )
            .where(Incident.organization_id == org)
        )
    else:
        query = select(model).where(model.organization_id == org)
    return model, query


def payload(kind, row, db, org):
    value = {"id": str(row.id)}
    if kind in ("alerts", "cases", "services", "audit"):
        value["organization_id"] = str(org)
    if kind == "alerts":
        value.update(
            source_id=row.source_id,
            original_severity=row.original_severity,
            effective_severity=row.effective_severity,
            priority=row.priority,
            suggested_severity=row.suggested_severity,
            human_review_state=row.human_review_state,
            correlation_id=str(row.correlation_id),
            created_at=row.created_at,
        )
        receipt = db.scalar(
            select(IngestReceipt).where(IngestReceipt.alert_id == row.id)
        )
        if receipt:
            source = db.get(IngestionSource, receipt.source_id)
            value["source"] = (
                {
                    "id": str(source.id),
                    "kind": source.kind,
                    "external_id": receipt.external_id,
                }
                if source
                else None
            )
            value["received_at"] = receipt.server_received_at
            value["evidence_refs"] = row.source_event.get("evidence_refs", [])
            value["title"] = row.source_event.get("payload", {}).get("title")
            value["source_rule_id"] = row.source_event.get("payload", {}).get(
                "source_rule_id"
            )
            value["source_level"] = row.source_event.get("payload", {}).get(
                "source_level"
            )
            value["occurred_at"] = row.source_event.get("occurred_at")
            case = db.scalar(
                select(Incident.id).where(
                    Incident.alert_id == row.id, Incident.organization_id == org
                )
            )
            value["case_id"] = str(case) if case else None
            value["processing_state"] = db.scalar(
                select(Incident.processing_state).where(Incident.alert_id == row.id)
            )
        else:
            value.update(source=None, evidence_refs=[], processing_state="unknown")
    elif kind == "cases":
        alert = db.get(SecurityAlert, row.alert_id)
        value.update(
            alert_id=str(row.alert_id),
            status=row.status,
            processing_state=row.processing_state,
            created_at=row.created_at,
        )
        if alert:
            value.update(
                original_severity=alert.original_severity,
                effective_severity=alert.effective_severity,
                suggested_severity=alert.suggested_severity,
                human_review_state=alert.human_review_state,
                priority=alert.priority,
                correlation_id=str(alert.correlation_id),
            )
            receipt = db.scalar(
                select(IngestReceipt).where(IngestReceipt.alert_id == alert.id)
            )
            if receipt:
                source = db.get(IngestionSource, receipt.source_id)
                value["source"] = (
                    {
                        "id": str(source.id),
                        "kind": source.kind,
                        "external_id": receipt.external_id,
                    }
                    if source
                    else None
                )
                value["evidence_refs"] = alert.source_event.get("evidence_refs", [])
    elif kind == "users":
        member = db.get(Membership, (row.id, org))
        value.update(active=row.active, role=member.role, created_at=row.created_at)
    elif kind == "services":
        value.update(
            active=row.active, permissions=row.permissions, created_at=row.created_at
        )
    elif kind == "audit":
        value.update(
            actor_id=row.actor_id,
            actor_type=row.actor_type,
            action=row.action,
            result=row.result,
            reason=row.reason,
            correlation_id=str(row.correlation_id),
            resource_id=str(row.resource_id) if row.resource_id else None,
            occurred_at=row.occurred_at,
            details=row.details,
        )
    return value


def list_resources(
    db, kind, org, *, limit, last=None, q=None, status=None, severity=None
):
    model, query = query_for(kind, org)
    search = {
        "alerts": SecurityAlert.source_id,
        "cases": Incident.status,
        "users": cast(User.id, String),
        "services": cast(ServiceIdentity.id, String),
        "audit": AuditLog.action,
    }[kind]
    if q:
        query = query.where(search.contains(q, autoescape=True))
    if status is not None:
        if kind != "cases":
            raise AuthorizationDenied(422, "filter_not_supported")
        query = query.where(Incident.status == status)
    if severity is not None:
        if kind != "alerts":
            raise AuthorizationDenied(422, "filter_not_supported")
        query = query.where(SecurityAlert.effective_severity == severity)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    if last:
        try:
            query = query.where(model.id > UUID(last))
        except ValueError:
            raise AuthorizationDenied(422, "invalid_cursor") from None
    rows = db.scalars(query.order_by(model.id).limit(limit + 1)).all()
    more = len(rows) > limit
    rows = rows[:limit]
    return (
        [payload(kind, row, db, org) for row in rows],
        total,
        str(rows[-1].id) if more else None,
    )


def get_resource(db, kind, org, identifier):
    model, query = query_for(kind, org)
    row = db.scalar(query.where(model.id == identifier))
    if row is None:
        raise AuthorizationDenied(404, "resource_not_visible", identifier)
    return payload(kind, row, db, org)
