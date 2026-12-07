"""Request-scoped authentication, authorization and audited transactions."""

from dataclasses import dataclass
from uuid import UUID

from fastapi import Request
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from .authorization import AuthorizationDenied, decision, effective_permissions, require
from .internal import (
    IdentityContext,
    LocalAccessDenied,
    lock_administration,
    resolve_service,
)
from .oidc import AuthenticationError, ProviderUnavailable
from .routes import SESSION
from .sessions import digest
import secrets
from urllib.parse import urlsplit


@dataclass
class AuthorizedOperation:
    db: Session
    actor: IdentityContext
    correlation: UUID


def csrf_check(request, row):
    origin = urlsplit(request.app.state.settings.bff_redirect_uri)
    expected = origin.scheme + "://" + origin.netloc
    token = request.headers.get("X-CSRF-Token", "")
    if (
        request.headers.get("Origin") != expected
        or not token
        or len(token) > 128
        or not secrets.compare_digest(digest(token), row.csrf_hash)
    ):
        raise AuthorizationDenied(reason="csrf_invalid")


def authenticate(request, db):
    authorization = request.headers.get("Authorization")
    if authorization is not None:
        try:
            scheme, token = authorization.split(" ", 1)
            if scheme.lower() != "bearer" or request.app.state.oidc_verifier is None:
                raise AuthenticationError()
            identity = request.app.state.oidc_verifier.verify_access_token(token)
            return resolve_service(
                db, identity, request.app.state.settings.oidc_service_clients
            ), None
        except ValueError:
            raise AuthenticationError() from None
    manager = request.app.state.session_manager
    if manager is None:
        raise LocalAccessDenied("session_required")
    return manager.current(db, request.cookies.get(SESSION))


def authorized(
    permission, *, human_only=False, service_only=False, administrative=False
):
    def dependency(request: Request):
        context = None
        correlation = UUID(request.state.request_id)
        resource = None
        try:
            with Session(request.app.state.engine) as db, db.begin():
                if administrative:
                    lock_administration(db)
                context, row = authenticate(request, db)
                context = effective_permissions(db, context)
                if service_only and context.identity_type != "service":
                    raise AuthorizationDenied(reason="service_identity_required")
                organization = request.path_params.get("org_id")
                resource = next(
                    (v for k, v in request.path_params.items() if k != "org_id"),
                    organization,
                )
                try:
                    organization = (
                        UUID(str(organization)) if organization is not None else None
                    )
                except ValueError:
                    raise AuthorizationDenied(422, "invalid_identifier") from None
                require(context, permission, organization, human_only=human_only)
                if request.method not in ("GET", "HEAD", "OPTIONS") and row is not None:
                    csrf_check(request, row)
                operation = AuthorizedOperation(db, context, correlation)
                yield operation
                decision(
                    db,
                    context,
                    "authorization.allowed",
                    correlation,
                    permission=permission,
                    resource=UUID(str(resource)) if resource else None,
                )
                db.flush()
        except (
            AuthorizationDenied,
            AuthenticationError,
            LocalAccessDenied,
            ProviderUnavailable,
        ) as error:
            status = (
                error.status
                if isinstance(error, AuthorizationDenied)
                else 503
                if isinstance(error, ProviderUnavailable)
                else 401
            )
            reason = (
                error.reason
                if isinstance(error, AuthorizationDenied)
                else "invalid_local_identity"
            )
            try:
                with Session(request.app.state.engine) as audit_db, audit_db.begin():
                    if context:
                        decision(
                            audit_db,
                            context,
                            "authorization.denied",
                            correlation,
                            resource=error.resource
                            if isinstance(error, AuthorizationDenied) and error.resource
                            else UUID(str(resource))
                            if resource and _is_uuid(resource)
                            else None,
                            result="denied",
                            reason=reason,
                            permission=permission,
                        )
                    else:
                        from .internal import identity_audit

                        identity_audit(
                            audit_db,
                            "authorization.denied",
                            correlation,
                            actor="anonymous",
                            actor_type="unknown",
                            result="denied",
                            reason=reason,
                        )
            except SQLAlchemyError:
                raise AuthorizationDenied(503, "dependency_unavailable") from None
            raise AuthorizationDenied(status, reason) from None
        except SQLAlchemyError:
            if context:
                try:
                    with (
                        Session(request.app.state.engine) as audit_db,
                        audit_db.begin(),
                    ):
                        decision(
                            audit_db,
                            context,
                            "authorization.error",
                            correlation,
                            result="error",
                            reason="dependency_unavailable",
                            permission=permission,
                        )
                except SQLAlchemyError:
                    import logging

                    logging.getLogger("autosoc.authorization").error(
                        "Authorization dependency unavailable",
                        extra={"correlation_id": str(correlation)},
                    )
            raise AuthorizationDenied(503, "dependency_unavailable") from None

    dependency.required_permission = permission
    dependency.human_only = human_only
    dependency.service_only = service_only
    return dependency


def _is_uuid(value):
    try:
        UUID(str(value))
        return True
    except ValueError:
        return False
