"""PostgreSQL-backed short-lived opaque human sessions."""

import base64
import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

from cryptography.fernet import Fernet
from sqlalchemy import select

from ..persistence.identity_models import LoginAttempt, UserSession
from .internal import (
    LocalAccessDenied,
    identity_audit,
    resolve_human,
    lock_administration,
)
from ..persistence.models import User


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def utcnow():
    return datetime.now(timezone.utc)


class SessionManager:
    def __init__(self, settings):
        self.settings = settings
        self.cipher = Fernet(Path(settings.session_key_file).read_bytes().strip())

    def start(self, session):
        state, binding, nonce, verifier = (secrets.token_urlsafe(32) for _ in range(4))
        session.add(
            LoginAttempt(
                state_hash=digest(state),
                binding_hash=digest(binding),
                nonce_hash=digest(nonce),
                verifier_ciphertext=self.cipher.encrypt(verifier.encode()).decode(),
                expires_at=utcnow() + timedelta(seconds=300),
            )
        )
        challenge = (
            base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest())
            .rstrip(b"=")
            .decode()
        )
        return state, binding, nonce, challenge

    def consume(self, session, state, binding):
        if not state or not binding or len(state) > 128 or len(binding) > 128:
            raise LocalAccessDenied("invalid_login_attempt")
        attempt = session.scalar(
            select(LoginAttempt)
            .where(LoginAttempt.state_hash == digest(state))
            .with_for_update()
        )
        if (
            not attempt
            or attempt.consumed_at is not None
            or attempt.expires_at <= utcnow()
            or not secrets.compare_digest(attempt.binding_hash, digest(binding))
        ):
            raise LocalAccessDenied("invalid_login_attempt")
        verifier = self.cipher.decrypt(
            attempt.verifier_ciphertext.encode(), ttl=300
        ).decode()
        attempt.consumed_at = utcnow()
        # Wipe transient encrypted material upon consumption.
        attempt.verifier_ciphertext = ""
        return verifier, attempt.nonce_hash

    def create(self, session, identity, correlation):
        lock_administration(session)
        context = resolve_human(session, identity.issuer, identity.subject)
        # Serialize login with deactivation: row state is rechecked after acquiring lock.
        user = session.scalar(
            select(User)
            .where(User.id == context.id)
            .execution_options(populate_existing=True)
        )
        if not user.active:
            raise LocalAccessDenied("human_not_active")
        token, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
        now = utcnow()
        row = UserSession(
            token_hash=digest(token),
            id=uuid4(),
            user_id=context.id,
            organization_id=context.organization_id,
            csrf_hash=digest(csrf),
            last_seen_at=now,
            expires_at=now + timedelta(seconds=self.settings.session_absolute_seconds),
        )
        session.add(row)
        identity_audit(
            session,
            "session.created",
            correlation,
            actor=str(context.id),
            actor_type="human",
            organization=context.organization_id,
            resource=row.id,
        )
        return token, csrf

    def current(self, session, token):
        if not token or len(token) > 128:
            raise LocalAccessDenied("session_required")
        row = session.scalar(
            select(UserSession)
            .where(UserSession.token_hash == digest(token))
            .with_for_update()
        )
        now = utcnow()
        if (
            not row
            or row.revoked_at is not None
            or row.expires_at <= now
            or row.last_seen_at + timedelta(seconds=self.settings.session_idle_seconds)
            <= now
        ):
            raise LocalAccessDenied("session_invalid")
        user = session.get(User, row.user_id)
        if not user or not user.active:
            raise LocalAccessDenied("human_not_active")
        context = resolve_human(session, user.issuer, user.subject)
        if context.organization_id != row.organization_id:
            raise LocalAccessDenied("session_scope_changed")
        row.last_seen_at = now
        return context, row
