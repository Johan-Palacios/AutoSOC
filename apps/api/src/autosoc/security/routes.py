"""Minimal BFF lifecycle and an internal identity demonstration endpoint."""

import secrets
from datetime import datetime, timezone
from urllib.parse import urlsplit
from uuid import UUID
from pydantic import BaseModel

from cryptography.fernet import InvalidToken
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse
from sqlalchemy.orm import Session

from .internal import LocalAccessDenied, identity_audit, lock_administration
from .oidc import AuthenticationError, ProviderUnavailable
from .sessions import digest
from .dependencies import internal_identity
from .internal import IdentityContext

router = APIRouter(prefix="/api/v1/auth")
SESSION = "__Host-autosoc_session"
ATTEMPT = "__Host-autosoc_login"
CSRF = "__Host-autosoc_csrf"


class IdentityContextResponse(BaseModel):
    identity_id: UUID
    identity_type: str
    organization_id: UUID
    state: str
    role: str | None
    permissions: list[str]


class SessionResponse(IdentityContextResponse):
    expires_at: datetime


def audit_rejection(request, action, reason, actor="anonymous", kind="unknown"):
    with Session(request.app.state.engine) as db, db.begin():
        identity_audit(
            db,
            action,
            UUID(request.state.request_id),
            actor=actor,
            actor_type=kind,
            result="denied",
            reason=reason,
        )


def enabled(request):
    if request.app.state.session_manager is None:
        raise HTTPException(503, "Human sessions unavailable")


def fail(request, action, reason, status=401):
    audit_rejection(request, action, reason)
    raise HTTPException(
        status, "Access denied" if status != 503 else "Identity provider unavailable"
    )


def cookie(response, name, value, max_age, httponly=True):
    response.set_cookie(
        name,
        value,
        max_age=max_age,
        secure=True,
        httponly=httponly,
        samesite="lax",
        path="/",
    )


def context_payload(context):
    return {
        "identity_id": str(context.id),
        "identity_type": context.identity_type,
        "organization_id": str(context.organization_id),
        "state": str(context.state),
        "role": context.role,
        "permissions": sorted(context.permissions),
    }


@router.get("/login")
def login(request: Request):
    enabled(request)
    try:
        with Session(request.app.state.engine) as db, db.begin():
            state, binding, nonce, challenge = request.app.state.session_manager.start(
                db
            )
            url = request.app.state.bff.authorize_url(state, nonce, challenge)
    except ProviderUnavailable:
        fail(request, "login.denied", "provider_unavailable", 503)
    response = RedirectResponse(url, status_code=302)
    cookie(response, ATTEMPT, binding, 300)
    return response


@router.get("/callback")
def callback(request: Request):
    enabled(request)
    # Reject duplicate parameters and oversized input before provider traffic.
    query = request.query_params
    if (
        len(query.getlist("state")) != 1
        or len(query.getlist("code")) != 1
        or not query.get("code")
        or len(query["code"]) > 4096
    ):
        fail(request, "login.denied", "invalid_callback")
    try:
        # Commit consumption before exchange so concurrent callbacks cannot reuse it.
        with Session(request.app.state.engine) as db, db.begin():
            verifier, nonce_hash = request.app.state.session_manager.consume(
                db, query["state"], request.cookies.get(ATTEMPT)
            )
        identity = request.app.state.bff.exchange(query["code"], verifier, nonce_hash)
        if identity.client_id not in request.app.state.settings.oidc_human_clients:
            raise LocalAccessDenied("human_client_required")
        with Session(request.app.state.engine) as db, db.begin():
            lock_administration(db)
            # Rotate any existing local session when establishing a fresh login.
            old = request.cookies.get(SESSION)
            if old:
                from ..persistence.identity_models import UserSession

                row = db.get(UserSession, digest(old))
                if row and row.revoked_at is None:
                    row.revoked_at = datetime.now(timezone.utc)
            token, csrf = request.app.state.session_manager.create(
                db, identity, UUID(request.state.request_id)
            )
    except ProviderUnavailable:
        fail(request, "login.denied", "provider_unavailable", 503)
    except (LocalAccessDenied, AuthenticationError, InvalidToken):
        fail(request, "login.denied", "invalid_or_unregistered_identity")
    response = RedirectResponse(
        request.app.state.settings.bff_success_path, status_code=303
    )
    response.delete_cookie(
        ATTEMPT, path="/", secure=True, httponly=True, samesite="lax"
    )
    cookie(
        response, SESSION, token, request.app.state.settings.session_absolute_seconds
    )
    cookie(
        response,
        CSRF,
        csrf,
        request.app.state.settings.session_absolute_seconds,
        httponly=False,
    )
    return response


@router.get("/session", response_model=SessionResponse)
def current_session(request: Request):
    enabled(request)
    try:
        with Session(request.app.state.engine) as db, db.begin():
            context, row = request.app.state.session_manager.current(
                db, request.cookies.get(SESSION)
            )
            from .authorization import effective_permissions

            context = effective_permissions(db, context)
            payload = context_payload(context)
            payload["expires_at"] = row.expires_at.isoformat()
    except LocalAccessDenied:
        fail(request, "session.denied", "invalid_session")
    return payload


@router.post("/logout")
def logout(request: Request):
    enabled(request)
    try:
        with Session(request.app.state.engine) as db, db.begin():
            context, row = request.app.state.session_manager.current(
                db, request.cookies.get(SESSION)
            )
            csrf = request.headers.get("X-CSRF-Token", "")
            origin = urlsplit(request.app.state.settings.bff_redirect_uri)
            expected = origin.scheme + "://" + origin.netloc
            if (
                request.headers.get("Origin") != expected
                or not csrf
                or len(csrf) > 128
                or not secrets.compare_digest(digest(csrf), row.csrf_hash)
            ):
                raise LocalAccessDenied("csrf_invalid")
            row.revoked_at = datetime.now(timezone.utc)
            identity_audit(
                db,
                "session.logout",
                UUID(request.state.request_id),
                actor=str(context.id),
                actor_type="human",
                organization=context.organization_id,
                resource=row.id,
            )
    except LocalAccessDenied as error:
        fail(
            request,
            "logout.denied",
            str(error),
            403 if str(error) == "csrf_invalid" else 401,
        )
    response = JSONResponse({"logged_out": True})
    for name in (SESSION, CSRF, ATTEMPT):
        response.delete_cookie(
            name, path="/", secure=True, httponly=name != CSRF, samesite="lax"
        )
    return response


@router.get("/context", response_model=IdentityContextResponse)
def internal_context(context: IdentityContext = Depends(internal_identity)):
    return context_payload(context)
