"""Database-backed permissions and organization-scoped role administration."""

from dataclasses import replace
from uuid import uuid4

from sqlalchemy import select, func
from sqlalchemy.orm import Session

from ..domain.access import ROLE_PERMISSIONS, Role
from ..persistence.identity_models import (
    PermissionDefinition,
    RoleDefinition,
    RoleGrant,
)
from ..persistence.models import AuditLog, Membership, User
from .internal import (
    IdentityContext,
    IdentityState,
    SERVICE_PERMISSIONS,
    lock_administration,
)

KNOWN_PERMISSIONS = frozenset().union(*ROLE_PERMISSIONS.values(), SERVICE_PERMISSIONS)


class AuthorizationDenied(Exception):
    def __init__(self, status=403, reason="permission_denied", resource=None):
        self.status, self.reason, self.resource = status, reason, resource


def initialize_catalog(db: Session):
    # Only initialize an empty catalog. Never reconstruct withdrawn grants.
    if db.scalar(select(RoleDefinition.name).limit(1)) is not None:
        return
    db.add_all(RoleDefinition(name=str(role)) for role in ROLE_PERMISSIONS)
    db.add_all(PermissionDefinition(name=p) for p in KNOWN_PERMISSIONS)
    db.flush()
    db.add_all(
        RoleGrant(role=str(role), permission=p)
        for role, permissions in ROLE_PERMISSIONS.items()
        for p in permissions
    )
    db.flush()


def effective_permissions(db: Session, context: IdentityContext) -> IdentityContext:
    if context.state != IdentityState.ACTIVE:
        raise AuthorizationDenied()
    if context.identity_type == "service":
        permissions = context.permissions
        if not permissions <= SERVICE_PERMISSIONS:
            raise AuthorizationDenied(reason="service_permission_invalid")
        registered = set(
            db.scalars(
                select(PermissionDefinition.name).where(
                    PermissionDefinition.name.in_(permissions)
                )
            )
        )
        # A.2 registries created without a catalog remain identity-only; no operational fallback.
        return replace(context, permissions=frozenset(registered & permissions))
    if context.role is None:
        return replace(context, permissions=frozenset())
    if context.role not in {str(role) for role in Role}:
        raise AuthorizationDenied(reason="role_unknown")
    permissions = frozenset(
        db.scalars(
            select(RoleGrant.permission)
            .join(
                PermissionDefinition, PermissionDefinition.name == RoleGrant.permission
            )
            .where(RoleGrant.role == context.role)
        )
    )
    if not permissions <= KNOWN_PERMISSIONS:
        raise AuthorizationDenied(reason="permission_unknown")
    return replace(context, permissions=permissions)


def require(context, permission, organization=None, *, human_only=False):
    if (
        permission not in KNOWN_PERMISSIONS
        or permission not in context.permissions
        or (human_only and context.identity_type != "human")
    ):
        raise AuthorizationDenied(reason="permission_denied")
    if organization is not None and organization != context.organization_id:
        raise AuthorizationDenied(404, "resource_not_visible", organization)


def decision(
    db,
    context,
    action,
    correlation,
    *,
    resource=None,
    result="success",
    reason=None,
    permission=None,
    details=None,
):
    safe = dict(details or {})
    if permission:
        safe["permission"] = permission
    db.add(
        AuditLog(
            id=uuid4(),
            actor_id=str(context.id),
            actor_type=context.identity_type,
            organization_id=context.organization_id,
            action=action,
            resource_id=resource,
            result=result,
            reason=reason,
            correlation_id=correlation,
            details=safe,
        )
    )


def change_role(db, context, organization, user_id, role, correlation):
    # The HTTP transaction acquires this same lock before session row locks.
    lock_administration(db)
    member = db.get(
        Membership, (context.id, context.organization_id), populate_existing=True
    )
    user = db.get(User, context.id, populate_existing=True)
    if not user or not user.active or not member:
        raise AuthorizationDenied(reason="actor_inactive")
    context = effective_permissions(db, replace(context, role=member.role))
    require(context, "roles:manage", organization, human_only=True)
    if context.role != str(Role.ADMINISTRATOR):
        raise AuthorizationDenied(reason="delegation_not_authorized")
    if user_id == context.id:
        raise AuthorizationDenied(reason="self_assignment_forbidden", resource=user_id)
    target = db.scalar(
        select(Membership)
        .where(
            Membership.user_id == user_id,
            Membership.organization_id == context.organization_id,
        )
        .with_for_update()
    )
    if not target:
        raise AuthorizationDenied(404, "resource_not_visible", user_id)
    if role is not None and (
        role not in {str(r) for r in Role} or not db.get(RoleDefinition, role)
    ):
        raise AuthorizationDenied(422, "role_unknown", user_id)
    target_user = db.get(User, user_id)
    if not target_user.active and role is not None:
        raise AuthorizationDenied(409, "target_inactive", user_id)
    old = target.role
    if old == str(Role.ADMINISTRATOR) and role != old and target_user.active:
        count = db.scalar(
            select(func.count())
            .select_from(Membership)
            .join(User)
            .where(
                Membership.organization_id == organization,
                Membership.role == old,
                User.active.is_(True),
            )
        )
        if count <= 1:
            raise AuthorizationDenied(409, "last_administrator", user_id)
    target.role = role
    decision(
        db,
        context,
        "role.assigned" if role else "role.revoked",
        correlation,
        resource=user_id,
        permission="roles:manage",
        details={"old_role": old, "new_role": role, "unchanged": old == role},
    )
    db.flush()
    return {"user_id": str(user_id), "organization_id": str(organization), "role": role}
