"""Minimal F01-A.3 surface: scoped reads and human role assignments."""
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, text

from .domain.access import Role
from .persistence.identity_models import RoleDefinition, RoleGrant
from .persistence.models import Membership, Organization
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
    severity: str | None = Field(default=None, pattern="^(LOW|MEDIUM|HIGH|CRITICAL)$")


class RoleAssignment(BaseModel):
    model_config = ConfigDict(extra="forbid")
    role: Role


def scoped_list(kind, permission, human):
    def endpoint(org_id: UUID, request: Request, query: Annotated[PageQuery, Depends()],
                 operation=Depends(authorized(permission, human_only=human), scope="function")):
        # Explicitly reject unknown query fields; older FastAPI Depends models may otherwise ignore them.
        if set(request.query_params) - set(PageQuery.model_fields):
            raise AuthorizationDenied(422, "unknown_filter")
        pagination = request.app.state.pagination
        if pagination is None:
            raise AuthorizationDenied(503, "pagination_unavailable")
        scope = {"actor": str(operation.actor.id), "organization": str(operation.actor.organization_id),
                 "kind": kind, "permission": permission, **query.model_dump(exclude={"cursor"})}
        last = pagination.decode(query.cursor, scope) if query.cursor else None
        items, total, next_id = list_resources(
            operation.db, kind, operation.actor.organization_id, limit=query.limit, last=last,
            q=query.q, status=query.status, severity=query.severity)
        return {"items": items, "total": total,
                "next_cursor": pagination.encode(scope, next_id) if next_id else None}
    endpoint.__name__ = "list_" + kind
    return endpoint


def scoped_detail(kind, permission, human):
    def endpoint(org_id: UUID, resource_id: UUID,
                 operation=Depends(authorized(permission, human_only=human), scope="function")):
        return get_resource(operation.db, kind, operation.actor.organization_id, resource_id)
    endpoint.__name__ = "get_" + kind
    return endpoint


for kind, permission, human in (
    ("alerts", "alerts:read", False), ("cases", "cases:read", False),
    ("users", "users:read", True), ("services", "services:read", True),
    ("audit", "audit:read", True),
):
    router.add_api_route("/organizations/{org_id}/" + kind,
                         scoped_list(kind, permission, human), methods=["GET"])
    router.add_api_route("/organizations/{org_id}/" + kind + "/{resource_id}",
                         scoped_detail(kind, permission, human), methods=["GET"])


@router.get("/system/status")
def system_status(operation=Depends(authorized("status:read"), scope="function")):
    operation.db.execute(text("SELECT 1"))
    return {"status": "ready"}


@router.get("/organizations")
def organizations(operation=Depends(authorized("organization:read"), scope="function")):
    row = operation.db.get(Organization, operation.actor.organization_id)
    if row is None:
        raise AuthorizationDenied(404, "resource_not_visible")
    return {"items": [{"id": str(row.id), "name": row.name}], "total": 1, "next_cursor": None}


@router.get("/organizations/{org_id}")
def organization(org_id: UUID, operation=Depends(authorized("organization:read"), scope="function")):
    row = operation.db.get(Organization, operation.actor.organization_id)
    if row is None:
        raise AuthorizationDenied(404, "resource_not_visible")
    return {"id": str(row.id), "name": row.name}


@router.get("/organizations/{org_id}/roles")
def roles(org_id: UUID, operation=Depends(authorized("roles:read", human_only=True), scope="function")):
    rows = operation.db.scalars(select(RoleDefinition).order_by(RoleDefinition.name)).all()
    return {"items": [{"name": r.name, "permissions": sorted(operation.db.scalars(
        select(RoleGrant.permission).where(RoleGrant.role == r.name)))} for r in rows],
        "total": len(rows), "next_cursor": None}


@router.get("/organizations/{org_id}/users/{user_id}/role")
def user_role(org_id: UUID, user_id: UUID,
              operation=Depends(authorized("roles:read", human_only=True), scope="function")):
    member = operation.db.get(Membership, (user_id, operation.actor.organization_id))
    if member is None:
        raise AuthorizationDenied(404, "resource_not_visible", user_id)
    return {"user_id": str(user_id), "organization_id": str(operation.actor.organization_id), "role": member.role}


@router.put("/organizations/{org_id}/users/{user_id}/role")
def assign_role(org_id: UUID, user_id: UUID, body: RoleAssignment,
                operation=Depends(authorized("roles:manage", human_only=True, administrative=True), scope="function")):
    return change_role(operation.db, operation.actor, org_id, user_id, str(body.role), operation.correlation)


@router.delete("/organizations/{org_id}/users/{user_id}/role")
def revoke_role(org_id: UUID, user_id: UUID,
                operation=Depends(authorized("roles:manage", human_only=True, administrative=True), scope="function")):
    return change_role(operation.db, operation.actor, org_id, user_id, None, operation.correlation)


@router.get("/organizations/{org_id}/settings")
def settings(org_id: UUID, request: Request,
             operation=Depends(authorized("settings:read", human_only=True), scope="function")):
    # Global capability read in authorized scope, not a tenant-specific settings store.
    return {"ai_enabled": request.app.state.settings.ai_enabled, "editable": False}
