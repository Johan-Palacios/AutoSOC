"""Central bearer authentication for HTTP endpoints."""

from dataclasses import dataclass

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .oidc import AuthenticationError, ProviderUnavailable
from .internal import IdentityContext

bearer = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class AuthenticatedIdentity:
    issuer: str
    subject: str
    identity_type: str


def authenticated_identity(
    request: Request, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)
) -> AuthenticatedIdentity:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            401, "Authentication required", headers={"WWW-Authenticate": "Bearer"}
        )
    verifier = request.app.state.oidc_verifier
    if verifier is None:
        raise HTTPException(503, "Identity provider unavailable")
    try:
        identity = verifier.verify_access_token(credentials.credentials)
    except AuthenticationError:
        raise HTTPException(
            401, "Invalid credentials", headers={"WWW-Authenticate": "Bearer"}
        ) from None
    except ProviderUnavailable:
        raise HTTPException(503, "Identity provider unavailable") from None
    kind = (
        "human"
        if identity.client_id in request.app.state.settings.oidc_human_clients
        else "service"
    )
    return AuthenticatedIdentity(identity.issuer, identity.subject, kind)


def internal_identity(request: Request) -> "IdentityContext":
    """Resolve a typed local identity; never turn arbitrary claims into authority."""
    from uuid import UUID
    from sqlalchemy.orm import Session
    from .internal import LocalAccessDenied, identity_audit, resolve_service

    authorization = request.headers.get("Authorization")
    try:
        with Session(request.app.state.engine) as db, db.begin():
            if authorization is not None:
                scheme, token = authorization.split(" ", 1)
                if (
                    scheme.lower() != "bearer"
                    or request.app.state.oidc_verifier is None
                ):
                    raise AuthenticationError("invalid bearer")
                external = request.app.state.oidc_verifier.verify_access_token(token)
                context = resolve_service(
                    db, external, request.app.state.settings.oidc_service_clients
                )
                identity_audit(
                    db,
                    "service.authenticated",
                    UUID(request.state.request_id),
                    actor=str(context.id),
                    actor_type="service",
                    organization=context.organization_id,
                    resource=context.id,
                )
            else:
                if request.app.state.session_manager is None:
                    raise LocalAccessDenied("session_unavailable")
                context, _ = request.app.state.session_manager.current(
                    db, request.cookies.get("__Host-autosoc_session")
                )
            from .authorization import effective_permissions

            with Session(request.app.state.engine) as db:
                context = effective_permissions(db, context)
            return context
    except (
        ValueError,
        AuthenticationError,
        LocalAccessDenied,
        ProviderUnavailable,
    ) as error:
        with Session(request.app.state.engine) as db, db.begin():
            identity_audit(
                db,
                "identity.denied",
                UUID(request.state.request_id),
                result="denied",
                actor="anonymous",
                actor_type="unknown",
                reason="invalid_local_identity",
            )
        raise HTTPException(
            503 if isinstance(error, ProviderUnavailable) else 401,
            "Identity provider unavailable"
            if isinstance(error, ProviderUnavailable)
            else "Access denied",
        ) from None
