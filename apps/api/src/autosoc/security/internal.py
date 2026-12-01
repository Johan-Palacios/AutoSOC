"""Local administrative operations and identity resolution.

Callers of administrative functions are restricted local operators, never web
claims. CLI token verification is separate from local provisioning approval.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import StrEnum
from uuid import UUID, uuid4

from sqlalchemy import select, text, update
from sqlalchemy.orm import Session

from ..domain.access import ROLE_PERMISSIONS, Role
from ..persistence.identity_models import (
    BootstrapState, PermissionDefinition, RoleDefinition, RoleGrant, UserSession,
)
from ..persistence.models import Membership, Organization, ServiceIdentity, User
from ..persistence.work import audit
from .oidc import TokenIdentity


class IdentityState(StrEnum):
    ACTIVE = "ACTIVE"
    DISABLED = "DISABLED"


class LocalAccessDenied(Exception):
    """Safe reason codes only; never attach credentials."""


@dataclass(frozen=True)
class IdentityContext:
    id: UUID
    identity_type: str
    organization_id: UUID
    state: IdentityState
    role: str | None = None
    permissions: frozenset[str] = frozenset()


def identity_audit(session, action, correlation, *, actor="local-operator",
                   actor_type="operator", organization=None, resource=None,
                   result="success", reason=None):
    audit(session, organization, actor, action, resource, correlation, result, reason, actor_type)


def lock_administration(session):
    # Transaction-scoped, shared by bootstrap and local account lifecycle commands.
    session.execute(text("SELECT pg_advisory_xact_lock(71012002)"))


def bootstrap(session: Session, identity: TokenIdentity, *, approved_issuer: str,
              approved_subject: str, human_clients: frozenset[str],
              organization_id: UUID, organization_name: str, correlation: UUID) -> UUID:
    lock_administration(session)
    if (identity.issuer != approved_issuer or identity.subject != approved_subject
            or identity.client_id not in human_clients):
        raise LocalAccessDenied("bootstrap_identity_not_approved")
    state = session.get(BootstrapState, 1)
    if state:
        user = session.get(User, state.user_id)
        org = session.get(Organization, state.organization_id)
        if (user.issuer, user.subject, org.id, org.name) != (
                approved_issuer, approved_subject, organization_id, organization_name):
            raise LocalAccessDenied("bootstrap_already_completed")
        identity_audit(session, "bootstrap.repeated", correlation, resource=user.id,
                       organization=org.id)
        return user.id
    if session.scalar(select(User.id).where(User.issuer == approved_issuer, User.subject == approved_subject)):
        raise LocalAccessDenied("bootstrap_existing_identity")
    if session.get(Organization, organization_id):
        raise LocalAccessDenied("bootstrap_existing_organization")
    org = Organization(id=organization_id, name=organization_name)
    user = User(id=uuid4(), issuer=identity.issuer, subject=identity.subject, active=True)
    session.add_all([org, user])
    session.flush()
    for role in ROLE_PERMISSIONS:
        if not session.get(RoleDefinition, str(role)):
            session.add(RoleDefinition(name=str(role)))
    for permission in set().union(*ROLE_PERMISSIONS.values()):
        if not session.get(PermissionDefinition, permission):
            session.add(PermissionDefinition(name=permission))
    session.flush()
    for role, permissions in ROLE_PERMISSIONS.items():
        for permission in permissions:
            if not session.get(RoleGrant, (str(role), permission)):
                session.add(RoleGrant(role=str(role), permission=permission))
    session.add(Membership(user_id=user.id, organization_id=org.id, role=str(Role.ADMINISTRATOR)))
    session.add(BootstrapState(id=1, organization_id=org.id, user_id=user.id))
    identity_audit(session, "bootstrap.completed", correlation, organization=org.id, resource=user.id)
    return user.id


def resolve_human(session, issuer, subject):
    user = session.scalar(select(User).where(User.issuer == issuer, User.subject == subject))
    if not user or not user.active:
        raise LocalAccessDenied("human_not_active")
    memberships = session.scalars(select(Membership).where(Membership.user_id == user.id)).all()
    # Scope selection for multiple memberships belongs to A.3. Fail closed.
    if len(memberships) != 1:
        raise LocalAccessDenied("human_scope_not_unique")
    membership = memberships[0]
    return IdentityContext(user.id, "human", membership.organization_id, IdentityState.ACTIVE,
                           membership.role)


def resolve_service(session, identity: TokenIdentity, service_clients):
    if identity.client_id not in service_clients:
        raise LocalAccessDenied("service_client_required")
    service = session.scalar(select(ServiceIdentity).where(
        ServiceIdentity.issuer == identity.issuer, ServiceIdentity.subject == identity.subject,
        ServiceIdentity.client_id == identity.client_id))
    if not service or not service.active or not set(service.permissions) <= SERVICE_PERMISSIONS:
        raise LocalAccessDenied("service_not_active")
    return IdentityContext(service.id, "service", service.organization_id, IdentityState.ACTIVE,
                           permissions=frozenset(service.permissions))


def provision_user(session, identity, organization, role, human_clients, correlation):
    lock_administration(session)
    if identity.client_id not in human_clients or not session.get(Organization, organization):
        raise LocalAccessDenied("human_provisioning_invalid")
    user = session.scalar(select(User).where(User.issuer == identity.issuer, User.subject == identity.subject))
    if user:
        raise LocalAccessDenied("human_already_registered")
    user = User(id=uuid4(), issuer=identity.issuer, subject=identity.subject, active=True)
    session.add(user)
    session.flush()
    session.add(Membership(user_id=user.id, organization_id=organization, role=str(Role(role))))
    identity_audit(session, "human.registered", correlation, organization=organization, resource=user.id)
    return user.id


SERVICE_PERMISSIONS = frozenset({"status:read", "alerts:ingest", "cases:read"})


def provision_service(session, identity, organization, permissions, service_clients, correlation):
    lock_administration(session)
    if (identity.client_id not in service_clients or not session.get(Organization, organization)
            or not set(permissions) <= SERVICE_PERMISSIONS):
        raise LocalAccessDenied("service_provisioning_invalid")
    existing = session.scalar(select(ServiceIdentity).where(
        ServiceIdentity.issuer == identity.issuer, ServiceIdentity.subject == identity.subject))
    if existing:
        if (existing.client_id, existing.organization_id, set(existing.permissions)) != (
                identity.client_id, organization, set(permissions)):
            raise LocalAccessDenied("service_already_registered")
        return existing.id
    row = ServiceIdentity(id=uuid4(), organization_id=organization, issuer=identity.issuer,
                          subject=identity.subject, client_id=identity.client_id,
                          permissions=sorted(permissions), active=True)
    session.add(row)
    identity_audit(session, "service.registered", correlation, organization=organization, resource=row.id)
    return row.id


def revoke_sessions(session, user_id, correlation, session_id=None):
    lock_administration(session)
    if not session.get(User, user_id):
        raise LocalAccessDenied("unknown_human")
    query = update(UserSession).where(UserSession.user_id == user_id, UserSession.revoked_at.is_(None))
    if session_id is not None:
        query = query.where(UserSession.id == session_id)
    count = session.execute(query.values(revoked_at=datetime.now(timezone.utc))).rowcount
    identity_audit(session, "session.revoked", correlation, resource=user_id)
    return count


def disable_identity(session, identity_id, kind, correlation):
    lock_administration(session)
    model = User if kind == "human" else ServiceIdentity
    row = session.get(model, identity_id)
    if not row:
        raise LocalAccessDenied("unknown_identity")
    if kind == "human" and row.active:
        admin_orgs = session.scalars(select(Membership.organization_id).where(
            Membership.user_id == row.id, Membership.role == str(Role.ADMINISTRATOR))).all()
        for org in admin_orgs:
            others = session.scalar(select(User.id).join(Membership).where(
                Membership.organization_id == org, Membership.role == str(Role.ADMINISTRATOR),
                User.active.is_(True), User.id != row.id))
            if not others:
                raise LocalAccessDenied("last_administrator")
        revoke_sessions(session, row.id, correlation)
    row.active = False
    identity_audit(session, kind + ".disabled", correlation, resource=row.id)
