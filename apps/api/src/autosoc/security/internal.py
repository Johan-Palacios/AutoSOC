"""Local administrative operations and identity resolution.

Callers of administrative functions are restricted local operators, never web
claims. CLI token verification is separate from local provisioning approval.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import StrEnum
import re
from uuid import UUID, uuid4

from sqlalchemy import select, text, update
from sqlalchemy.orm import Session

from ..domain.access import Role
from ..persistence.identity_models import (
    BootstrapState,
    UserSession,
)
from ..persistence.models import (
    IngestionSource,
    Membership,
    Organization,
    ServiceIdentity,
    User,
)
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


def identity_audit(
    session,
    action,
    correlation,
    *,
    actor="local-operator",
    actor_type="operator",
    organization=None,
    resource=None,
    result="success",
    reason=None,
):
    audit(
        session,
        organization,
        actor,
        action,
        resource,
        correlation,
        result,
        reason,
        actor_type,
    )


def lock_administration(session):
    # Transaction-scoped, shared by bootstrap and local account lifecycle commands.
    session.execute(text("SELECT pg_advisory_xact_lock(71012002)"))


def lock_ingestion_resource(session, kind: str, identifier: UUID):
    """Serialize ingest against local revocation without granting row UPDATE rights to API."""
    if kind not in {"service", "source"}:
        raise ValueError("invalid ingestion lock scope")
    session.execute(
        text("SELECT pg_advisory_xact_lock(hashtextextended(:resource, 71012002))"),
        {"resource": kind + ":" + str(identifier)},
    )


def bootstrap(
    session: Session,
    identity: TokenIdentity,
    *,
    approved_issuer: str,
    approved_subject: str,
    human_clients: frozenset[str],
    organization_id: UUID,
    organization_name: str,
    correlation: UUID,
) -> UUID:
    lock_administration(session)
    if (
        identity.issuer != approved_issuer
        or identity.subject != approved_subject
        or identity.client_id not in human_clients
    ):
        raise LocalAccessDenied("bootstrap_identity_not_approved")
    state = session.get(BootstrapState, 1)
    if state:
        user = session.get(User, state.user_id)
        org = session.get(Organization, state.organization_id)
        if (user.issuer, user.subject, org.id, org.name) != (
            approved_issuer,
            approved_subject,
            organization_id,
            organization_name,
        ):
            raise LocalAccessDenied("bootstrap_already_completed")
        identity_audit(
            session,
            "bootstrap.repeated",
            correlation,
            resource=user.id,
            organization=org.id,
        )
        return user.id
    if session.scalar(
        select(User.id).where(
            User.issuer == approved_issuer, User.subject == approved_subject
        )
    ):
        raise LocalAccessDenied("bootstrap_existing_identity")
    if session.get(Organization, organization_id):
        raise LocalAccessDenied("bootstrap_existing_organization")
    org = Organization(id=organization_id, name=organization_name)
    user = User(
        id=uuid4(), issuer=identity.issuer, subject=identity.subject, active=True
    )
    session.add_all([org, user])
    session.flush()
    from .authorization import initialize_catalog

    initialize_catalog(session)
    session.add(
        Membership(
            user_id=user.id, organization_id=org.id, role=str(Role.ADMINISTRATOR)
        )
    )
    session.add(BootstrapState(id=1, organization_id=org.id, user_id=user.id))
    identity_audit(
        session,
        "bootstrap.completed",
        correlation,
        organization=org.id,
        resource=user.id,
    )
    return user.id


def resolve_human(session, issuer, subject):
    user = session.scalar(
        select(User).where(User.issuer == issuer, User.subject == subject)
    )
    if not user or not user.active:
        raise LocalAccessDenied("human_not_active")
    memberships = session.scalars(
        select(Membership).where(Membership.user_id == user.id)
    ).all()
    # Scope selection for multiple memberships belongs to A.3. Fail closed.
    if len(memberships) != 1:
        raise LocalAccessDenied("human_scope_not_unique")
    membership = memberships[0]
    return IdentityContext(
        user.id,
        "human",
        membership.organization_id,
        IdentityState.ACTIVE,
        membership.role,
    )


def resolve_service(session, identity: TokenIdentity, service_clients):
    if identity.client_id not in service_clients:
        raise LocalAccessDenied("service_client_required")
    service = session.scalar(
        select(ServiceIdentity).where(
            ServiceIdentity.issuer == identity.issuer,
            ServiceIdentity.subject == identity.subject,
            ServiceIdentity.client_id == identity.client_id,
        )
    )
    if (
        not service
        or not service.active
        or not set(service.permissions) <= SERVICE_PERMISSIONS
    ):
        raise LocalAccessDenied("service_not_active")
    return IdentityContext(
        service.id,
        "service",
        service.organization_id,
        IdentityState.ACTIVE,
        permissions=frozenset(service.permissions),
    )


def provision_user(session, identity, organization, role, human_clients, correlation):
    lock_administration(session)
    from .authorization import initialize_catalog

    initialize_catalog(session)
    if identity.client_id not in human_clients or not session.get(
        Organization, organization
    ):
        raise LocalAccessDenied("human_provisioning_invalid")
    user = session.scalar(
        select(User).where(
            User.issuer == identity.issuer, User.subject == identity.subject
        )
    )
    if user:
        raise LocalAccessDenied("human_already_registered")
    user = User(
        id=uuid4(), issuer=identity.issuer, subject=identity.subject, active=True
    )
    session.add(user)
    session.flush()
    session.add(
        Membership(user_id=user.id, organization_id=organization, role=str(Role(role)))
    )
    identity_audit(
        session,
        "human.registered",
        correlation,
        organization=organization,
        resource=user.id,
    )
    return user.id


SERVICE_PERMISSIONS = frozenset({"status:read", "alerts:ingest", "cases:read"})


def provision_service(
    session, identity, organization, permissions, service_clients, correlation
):
    lock_administration(session)
    from .authorization import initialize_catalog

    initialize_catalog(session)
    if (
        identity.client_id not in service_clients
        or not session.get(Organization, organization)
        or not set(permissions) <= SERVICE_PERMISSIONS
    ):
        raise LocalAccessDenied("service_provisioning_invalid")
    existing = session.scalar(
        select(ServiceIdentity).where(
            ServiceIdentity.issuer == identity.issuer,
            ServiceIdentity.subject == identity.subject,
        )
    )
    if existing:
        if (
            existing.client_id,
            existing.organization_id,
            set(existing.permissions),
        ) != (identity.client_id, organization, set(permissions)):
            raise LocalAccessDenied("service_already_registered")
        return existing.id
    row = ServiceIdentity(
        id=uuid4(),
        organization_id=organization,
        issuer=identity.issuer,
        subject=identity.subject,
        client_id=identity.client_id,
        permissions=sorted(permissions),
        active=True,
    )
    session.add(row)
    identity_audit(
        session,
        "service.registered",
        correlation,
        organization=organization,
        resource=row.id,
    )
    return row.id


def provision_ingestion_source(
    session, source_id, organization, service_id, kind, correlation
):
    """Bind a source namespace to one registered service through the local bootstrap authority."""
    lock_administration(session)
    lock_ingestion_resource(session, "service", service_id)
    lock_ingestion_resource(session, "source", source_id)
    service = session.get(ServiceIdentity, service_id)
    if (
        not service
        or not service.active
        or service.organization_id != organization
        or not re.fullmatch(r"[a-z][a-z0-9._-]{0,79}", kind)
    ):
        raise LocalAccessDenied("ingestion_source_invalid")
    existing = session.get(IngestionSource, source_id)
    if existing:
        if (existing.organization_id, existing.service_identity_id, existing.kind) != (
            organization,
            service_id,
            kind,
        ):
            raise LocalAccessDenied("ingestion_source_conflict")
        if not existing.active:
            raise LocalAccessDenied("ingestion_source_revoked")
        return existing.id
    source = IngestionSource(
        id=source_id,
        organization_id=organization,
        service_identity_id=service_id,
        kind=kind,
        active=True,
    )
    session.add(source)
    identity_audit(
        session,
        "ingestion_source.registered",
        correlation,
        organization=organization,
        resource=source.id,
    )
    return source.id


def revoke_ingestion_source(session, source_id, organization, correlation):
    lock_administration(session)
    lock_ingestion_resource(session, "source", source_id)
    source = session.get(IngestionSource, source_id)
    if not source or source.organization_id != organization:
        raise LocalAccessDenied("ingestion_source_not_found")
    source.active = False
    identity_audit(
        session,
        "ingestion_source.revoked",
        correlation,
        organization=organization,
        resource=source.id,
    )
    return source.id


def revoke_sessions(session, user_id, correlation, session_id=None):
    lock_administration(session)
    if not session.get(User, user_id):
        raise LocalAccessDenied("unknown_human")
    query = update(UserSession).where(
        UserSession.user_id == user_id, UserSession.revoked_at.is_(None)
    )
    if session_id is not None:
        query = query.where(UserSession.id == session_id)
    count = session.execute(
        query.values(revoked_at=datetime.now(timezone.utc))
    ).rowcount
    identity_audit(session, "session.revoked", correlation, resource=user_id)
    return count


def disable_identity(session, identity_id, kind, correlation):
    lock_administration(session)
    if kind == "service":
        lock_ingestion_resource(session, "service", identity_id)
    model = User if kind == "human" else ServiceIdentity
    row = session.get(model, identity_id)
    if not row:
        raise LocalAccessDenied("unknown_identity")
    if kind == "human" and row.active:
        admin_orgs = session.scalars(
            select(Membership.organization_id).where(
                Membership.user_id == row.id, Membership.role == str(Role.ADMINISTRATOR)
            )
        ).all()
        for org in admin_orgs:
            others = session.scalar(
                select(User.id)
                .join(Membership)
                .where(
                    Membership.organization_id == org,
                    Membership.role == str(Role.ADMINISTRATOR),
                    User.active.is_(True),
                    User.id != row.id,
                )
            )
            if not others:
                raise LocalAccessDenied("last_administrator")
        revoke_sessions(session, row.id, correlation)
    row.active = False
    identity_audit(session, kind + ".disabled", correlation, resource=row.id)
