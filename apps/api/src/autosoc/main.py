"""Minimal FastAPI entry point for the F01 foundation."""
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy import create_engine, text

from .config import Settings
from .security.dependencies import AuthenticatedIdentity, authenticated_identity
from .security.oidc import OIDCVerifier
from .security.bff import BFFClient
from .security.sessions import SessionManager
from .security.routes import router


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    engine = create_engine(settings.database_url, pool_pre_ping=True)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        yield
        engine.dispose()

    app = FastAPI(title="AutoSOC API", version="0.1.0", lifespan=lifespan)
    app.state.engine = engine
    app.state.settings = settings
    clients = settings.oidc_human_clients | settings.oidc_service_clients
    app.state.oidc_verifier = OIDCVerifier(
        settings.oidc_issuer, settings.oidc_audience, ca_file=settings.oidc_ca_file,
        allowed_clients=clients,
    ) if clients else None

    app.state.session_manager = SessionManager(settings) if settings.bff_client_id else None
    app.state.bff = BFFClient(settings, app.state.oidc_verifier) if settings.bff_client_id else None
    app.include_router(router)

    @app.get("/api/v1/auth/me")
    def me(identity: AuthenticatedIdentity = Depends(authenticated_identity)):
        return {"authenticated": True, "subject": identity.subject,
                "issuer": identity.issuer, "identity_type": identity.identity_type}

    @app.middleware("http")
    async def correlation(request: Request, call_next):
        request.state.request_id = str(uuid4())
        response = await call_next(request)
        response.headers["X-Request-ID"] = request.state.request_id
        if request.url.path.startswith("/api/v1/auth/"):
            response.headers["Cache-Control"] = "no-store"
            response.headers["Referrer-Policy"] = "no-referrer"
            response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @app.get("/api/v1/health/live")
    def live():
        return {"status": "ok"}

    @app.get("/api/v1/health/ready")
    def ready(request: Request):
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
                if settings.environment != "test":
                    revision = connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one_or_none()
                    if revision != "0002":
                        raise RuntimeError("database revision does not match application")
        except Exception:
            return JSONResponse(
                status_code=503,
                media_type="application/problem+json",
                content={"type": "about:blank", "title": "Service unavailable", "status": 503,
                         "detail": "Database unavailable", "request_id": request.state.request_id},
            )
        return {"status": "ready"}

    return app
