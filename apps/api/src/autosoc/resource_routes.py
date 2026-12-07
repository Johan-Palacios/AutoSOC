"""Minimal F01-A.3 surface: scoped reads and human role assignments."""

from typing import Annotated, Any, Generic, TypeVar
from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select, text

from .domain.access import Role
from .persistence.identity_models import RoleDefinition, RoleGrant
from .persistence.models import (
    DurableJob,
    Incident,
    Membership,
    Organization,
    OutboxEvent,
    SecurityAlert,
)
from .persistence.resources import get_resource, list_resources
from .security.authorization import AuthorizationDenied, change_role
from .security.operational import authorized

router = APIRouter(prefix="/api/v1")


class PageQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")
    limit: int = Field(default=25, ge=1, le=100)
    cursor: str | None = Field(default=None, max_length=4096)
    q: str | None = Field(default=None, min_length=1, max_length=128)
    status: str | None = Field(default=None, max_length=30)
    severity: str | None = Field(
        default=None, pattern="^(INFO|LOW|MEDIUM|HIGH|CRITICAL)$"
    )


class RoleAssignment(BaseModel):
    model_config = ConfigDict(extra="forbid")
    role: Role


class OverviewResponse(BaseModel):
    alerts_total: int | None
    alerts_critical: int | None
    cases_open: int | None


class ProcessingItem(BaseModel):
    id: UUID
    case_id: UUID
    state: str
    attempts: int
    due_at: datetime


class ProcessingPage(BaseModel):
    items: list[ProcessingItem]
    total: int
    next_cursor: str | None


class SourceView(BaseModel):
    id: UUID
    kind: str
    external_id: str


class AlertView(BaseModel):
    id: UUID
    organization_id: UUID
    source_id: str
    original_severity: str
    effective_severity: str
    suggested_severity: str | None
    human_review_state: str
    priority: str
    correlation_id: UUID
    created_at: datetime
    source: SourceView | None = None
    received_at: datetime | None = None
    occurred_at: datetime | None = None
    evidence_refs: list[UUID] = []
    title: str | None = None
    source_rule_id: str | None = None
    source_level: int | None = None
    case_id: UUID | None = None
    processing_state: str | None = None


class CaseView(BaseModel):
    id: UUID
    organization_id: UUID
    alert_id: UUID
    status: str
    processing_state: str
    created_at: datetime
    original_severity: str | None = None
    effective_severity: str | None = None
    suggested_severity: str | None = None
    human_review_state: str | None = None
    priority: str | None = None
    correlation_id: UUID | None = None
    source: SourceView | None = None
    evidence_refs: list[UUID] = []


class UserView(BaseModel):
    id: UUID
    active: bool
    role: str | None
    created_at: datetime


class ServiceView(BaseModel):
    id: UUID
    organization_id: UUID
    active: bool
    permissions: list[str]
    created_at: datetime


class AuditView(BaseModel):
    id: UUID
    organization_id: UUID
    actor_id: str
    actor_type: str
    action: str
    result: str
    reason: str | None
    correlation_id: UUID
    resource_id: UUID | None
    occurred_at: datetime
    details: dict[str, Any]


T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    next_cursor: str | None


RESOURCE_SCHEMAS = {
    "alerts": AlertView,
    "cases": CaseView,
    "users": UserView,
    "services": ServiceView,
    "audit": AuditView,
}


def scoped_list(kind, permission, human):
    def endpoint(
        org_id: UUID,
        request: Request,
        query: Annotated[PageQuery, Depends()],
        operation=Depends(authorized(permission, human_only=human), scope="function"),
    ):
        # Explicitly reject unknown query fields; older FastAPI Depends models may otherwise ignore them.
        if set(request.query_params) - set(PageQuery.model_fields):
            raise AuthorizationDenied(422, "unknown_filter")
        pagination = request.app.state.pagination
        if pagination is None:
            raise AuthorizationDenied(503, "pagination_unavailable")
        scope = {
            "actor": str(operation.actor.id),
            "organization": str(operation.actor.organization_id),
            "kind": kind,
            "permission": permission,
            **query.model_dump(exclude={"cursor"}),
        }
        last = pagination.decode(query.cursor, scope) if query.cursor else None
        items, total, next_id = list_resources(
            operation.db,
            kind,
            operation.actor.organization_id,
            limit=query.limit,
            last=last,
            q=query.q,
            status=query.status,
            severity=query.severity,
        )
        return {
            "items": items,
            "total": total,
            "next_cursor": pagination.encode(scope, next_id) if next_id else None,
        }

    endpoint.__name__ = "list_" + kind
    return endpoint


def scoped_detail(kind, permission, human):
    def endpoint(
        org_id: UUID,
        resource_id: UUID,
        operation=Depends(authorized(permission, human_only=human), scope="function"),
    ):
        return get_resource(
            operation.db, kind, operation.actor.organization_id, resource_id
        )

    endpoint.__name__ = "get_" + kind
    return endpoint


for kind, permission, human in (
    ("alerts", "alerts:read", False),
    ("cases", "cases:read", False),
    ("users", "users:read", True),
    ("services", "services:read", True),
    ("audit", "audit:read", True),
):
    router.add_api_route(
        "/organizations/{org_id}/" + kind,
        scoped_list(kind, permission, human),
        methods=["GET"],
        response_model=Page[RESOURCE_SCHEMAS[kind]],
    )
    router.add_api_route(
        "/organizations/{org_id}/" + kind + "/{resource_id}",
        scoped_detail(kind, permission, human),
        methods=["GET"],
        response_model=RESOURCE_SCHEMAS[kind],
    )


@router.get("/system/status")
def system_status(operation=Depends(authorized("status:read"), scope="function")):
    operation.db.execute(text("SELECT 1"))
    return {"status": "ready"}


@router.get("/organizations/{org_id}/overview", response_model=OverviewResponse)
def overview(
    org_id: UUID,
    operation=Depends(authorized("status:read", human_only=True), scope="function"),
):
    db, actor = operation.db, operation.actor
    counts = {"alerts_total": None, "alerts_critical": None, "cases_open": None}
    if "alerts:read" in actor.permissions or "aggregates:read" in actor.permissions:
        counts["alerts_total"] = db.scalar(
            select(func.count())
            .select_from(SecurityAlert)
            .where(SecurityAlert.organization_id == org_id)
        )
        counts["alerts_critical"] = db.scalar(
            select(func.count())
            .select_from(SecurityAlert)
            .where(
                SecurityAlert.organization_id == org_id,
                SecurityAlert.effective_severity == "CRITICAL",
            )
        )
    if "cases:read" in actor.permissions or "aggregates:read" in actor.permissions:
        counts["cases_open"] = db.scalar(
            select(func.count())
            .select_from(Incident)
            .where(Incident.organization_id == org_id, Incident.status == "open")
        )
    return counts


@router.get("/organizations/{org_id}/processing", response_model=ProcessingPage)
def processing(
    org_id: UUID,
    request: Request,
    limit: int = 25,
    cursor: str | None = None,
    operation=Depends(authorized("cases:read", human_only=True), scope="function"),
):
    if (
        set(request.query_params) - {"limit", "cursor"}
        or not 1 <= limit <= 100
        or (cursor and len(cursor) > 4096)
    ):
        raise AuthorizationDenied(422, "invalid_pagination")
    pagination = request.app.state.pagination
    if pagination is None:
        raise AuthorizationDenied(503, "pagination_unavailable")
    scope = {
        "actor": str(operation.actor.id),
        "organization": str(org_id),
        "kind": "processing",
        "permission": "cases:read",
        "limit": limit,
    }
    last = pagination.decode(cursor, scope) if cursor else None
    query = (
        select(
            DurableJob.id,
            OutboxEvent.aggregate_id,
            DurableJob.state,
            DurableJob.attempts,
            DurableJob.due_at,
        )
        .join(OutboxEvent, DurableJob.event_id == OutboxEvent.id)
        .join(
            Incident,
            (Incident.id == OutboxEvent.aggregate_id)
            & (Incident.organization_id == OutboxEvent.organization_id),
        )
        .where(OutboxEvent.organization_id == org_id)
    )
    total = operation.db.scalar(select(func.count()).select_from(query.subquery()))
    if last:
        try:
            query = query.where(DurableJob.id > UUID(last))
        except ValueError:
            raise AuthorizationDenied(422, "invalid_cursor") from None
    rows = operation.db.execute(query.order_by(DurableJob.id).limit(limit + 1)).all()
    more = len(rows) > limit
    rows = rows[:limit]
    return {
        "items": [
            {
                "id": str(row.id),
                "case_id": str(row.aggregate_id),
                "state": row.state,
                "attempts": row.attempts,
                "due_at": row.due_at,
            }
            for row in rows
        ],
        "total": total,
        "next_cursor": pagination.encode(scope, str(rows[-1].id)) if more else None,
    }


@router.get("/organizations")
def organizations(operation=Depends(authorized("organization:read"), scope="function")):
    row = operation.db.get(Organization, operation.actor.organization_id)
    if row is None:
        raise AuthorizationDenied(404, "resource_not_visible")
    return {
        "items": [{"id": str(row.id), "name": row.name}],
        "total": 1,
        "next_cursor": None,
    }


@router.get("/organizations/{org_id}")
def organization(
    org_id: UUID, operation=Depends(authorized("organization:read"), scope="function")
):
    row = operation.db.get(Organization, operation.actor.organization_id)
    if row is None:
        raise AuthorizationDenied(404, "resource_not_visible")
    return {"id": str(row.id), "name": row.name}


@router.get("/organizations/{org_id}/roles")
def roles(
    org_id: UUID,
    operation=Depends(authorized("roles:read", human_only=True), scope="function"),
):
    rows = operation.db.scalars(
        select(RoleDefinition).order_by(RoleDefinition.name)
    ).all()
    return {
        "items": [
            {
                "name": r.name,
                "permissions": sorted(
                    operation.db.scalars(
                        select(RoleGrant.permission).where(RoleGrant.role == r.name)
                    )
                ),
            }
            for r in rows
        ],
        "total": len(rows),
        "next_cursor": None,
    }


@router.get("/organizations/{org_id}/users/{user_id}/role")
def user_role(
    org_id: UUID,
    user_id: UUID,
    operation=Depends(authorized("roles:read", human_only=True), scope="function"),
):
    member = operation.db.get(Membership, (user_id, operation.actor.organization_id))
    if member is None:
        raise AuthorizationDenied(404, "resource_not_visible", user_id)
    return {
        "user_id": str(user_id),
        "organization_id": str(operation.actor.organization_id),
        "role": member.role,
    }


@router.put("/organizations/{org_id}/users/{user_id}/role")
def assign_role(
    org_id: UUID,
    user_id: UUID,
    body: RoleAssignment,
    operation=Depends(
        authorized("roles:manage", human_only=True, administrative=True),
        scope="function",
    ),
):
    return change_role(
        operation.db,
        operation.actor,
        org_id,
        user_id,
        str(body.role),
        operation.correlation,
    )


@router.delete("/organizations/{org_id}/users/{user_id}/role")
def revoke_role(
    org_id: UUID,
    user_id: UUID,
    operation=Depends(
        authorized("roles:manage", human_only=True, administrative=True),
        scope="function",
    ),
):
    return change_role(
        operation.db, operation.actor, org_id, user_id, None, operation.correlation
    )


@router.get("/organizations/{org_id}/settings")
def settings(
    org_id: UUID,
    request: Request,
    operation=Depends(authorized("settings:read", human_only=True), scope="function"),
):
    # Global capability read in authorized scope, not a tenant-specific settings store.
    return {"ai_enabled": request.app.state.settings.ai_enabled, "editable": False}
