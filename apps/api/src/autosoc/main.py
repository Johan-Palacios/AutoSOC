"""Minimal FastAPI entry point for the F01 foundation."""

from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi.exception_handlers import (
    request_validation_exception_handler,
    http_exception_handler,
)
from starlette.exceptions import HTTPException as StarletteHTTPException
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from pydantic import BaseModel, ConfigDict

from .database import DatabaseSecurityError

from .config import Settings
from .security.dependencies import AuthenticatedIdentity, authenticated_identity
from .security.oidc import OIDCVerifier
from .security.bff import BFFClient
from .security.sessions import SessionManager
from .security.routes import router
from .resource_routes import router as resource_router
from .ingestion_routes import (
    router as ingestion_router,
    openapi_security as ingestion_openapi_security,
)
from .request_limits import IngestionBodyLimitMiddleware
from .security.limits import IngestRateLimiter
from .security.authorization import AuthorizationDenied
from .security.pagination import Pagination
from .persistence.schema_revision import EXPECTED_SCHEMA_REVISION


class ProblemResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: str
    title: str
    status: int
    detail: str
    request_id: str


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    from .database import runtime_engine
    from sqlalchemy.engine import make_url

    if (
        make_url(settings.database_url).get_backend_name() == "sqlite"
        and settings.environment == "test"
    ):
        engine = create_engine(settings.database_url, pool_pre_ping=True)
    else:
        engine = runtime_engine(settings.database_url, "api")

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        yield
        engine.dispose()

    docs_enabled = settings.environment != "production" or settings.enable_api_docs
    app = FastAPI(
        title="AutoSOC API",
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/docs" if docs_enabled else None,
        redoc_url="/redoc" if docs_enabled else None,
        openapi_url="/openapi.json" if docs_enabled else None,
    )
    app.state.engine = engine
    app.state.settings = settings
    app.state.ingest_limiter = IngestRateLimiter(
        rate_per_second=settings.ingest_rate_per_second, burst=settings.ingest_burst
    )
    clients = settings.oidc_human_clients | settings.oidc_service_clients
    app.state.oidc_verifier = (
        OIDCVerifier(
            settings.oidc_issuer,
            settings.oidc_audience,
            ca_file=settings.oidc_ca_file,
            allowed_clients=clients,
        )
        if clients
        else None
    )

    app.state.session_manager = (
        SessionManager(settings) if settings.bff_client_id else None
    )
    app.state.bff = (
        BFFClient(settings, app.state.oidc_verifier) if settings.bff_client_id else None
    )
    key_path = settings.pagination_key_file or settings.session_key_file
    app.state.pagination = Pagination(key_path) if key_path else None
    app.include_router(router)
    app.include_router(resource_router)
    app.include_router(ingestion_router)
    app.add_middleware(
        IngestionBodyLimitMiddleware, max_bytes=settings.ingest_max_bytes
    )

    original_openapi = app.openapi

    def secured_openapi():
        schema = original_openapi()
        schema.setdefault("components", {}).setdefault("securitySchemes", {})[
            "SessionCookie"
        ] = {"type": "apiKey", "in": "cookie", "name": "__Host-autosoc_session"}
        schema.setdefault("components", {}).setdefault("securitySchemes", {})[
            "HTTPBearer"
        ] = {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"}
        schema["components"].setdefault("schemas", {})["ProblemResponse"] = (
            ProblemResponse.model_json_schema()
        )
        for route in resource_router.routes:
            for dependency in route.dependant.dependencies:
                permission = getattr(dependency.call, "required_permission", None)
                if permission:
                    for method in route.methods:
                        operation = schema["paths"][route.path][method.lower()]
                        operation["x-required-permission"] = permission
                        operation["x-scope"] = "organization"
                        operation["x-csrf-required"] = method in {
                            "PUT",
                            "POST",
                            "DELETE",
                            "PATCH",
                        }
                        operation["security"] = [{"SessionCookie": []}]
                        if not dependency.call.human_only:
                            operation["security"].append({"HTTPBearer": []})
        ingestion_openapi_security(app, schema)
        descriptions = {
            401: "Authentication required or session invalid",
            403: "Authenticated identity lacks the required permission or scope",
            404: "Resource is absent or outside the authorized organization",
            409: "Idempotency or security invariant conflict",
            413: "Request body exceeds the configured maximum",
            422: "Request validation failed",
            429: "Service ingestion rate limit exceeded; Retry-After is returned",
            503: "Persistence or identity dependency is unavailable",
        }
        for path, operations in schema["paths"].items():
            for method, operation in operations.items():
                if not isinstance(operation, dict) or "responses" not in operation:
                    continue
                statuses = set()
                if operation.get("x-required-permission"):
                    statuses.update({401, 403, 404, 422, 503})
                    if path == "/api/v1/events":
                        statuses.update({409, 413, 429})
                    if path.endswith("/users/{user_id}/role") and method in {
                        "put",
                        "delete",
                    }:
                        statuses.add(409)
                elif path == "/api/v1/health/ready":
                    statuses.add(503)
                elif path == "/api/v1/auth/me":
                    statuses.update({401, 503})
                elif path == "/api/v1/auth/login":
                    statuses.add(503)
                elif path == "/api/v1/auth/callback":
                    statuses.update({401, 503})
                elif path == "/api/v1/auth/session":
                    statuses.update({401, 503})
                elif path == "/api/v1/auth/logout":
                    statuses.update({401, 403, 503})
                elif path == "/api/v1/auth/context":
                    statuses.update({401, 403, 503})
                for status in statuses:
                    operation["responses"][str(status)] = {
                        "description": descriptions[status],
                        "content": {
                            "application/problem+json": {
                                "schema": {
                                    "$ref": "#/components/schemas/ProblemResponse"
                                }
                            }
                        },
                    }
        return schema

    app.openapi = secured_openapi

    @app.exception_handler(SQLAlchemyError)
    @app.exception_handler(DatabaseSecurityError)
    async def persistence_unavailable(request: Request, error: Exception):
        # The transaction has unwound before this handler. Never log exception
        # strings, SQL, credentials or attempt a second write to an unavailable DB.
        import logging

        logging.getLogger("autosoc.persistence").error(
            "Persistence dependency unavailable",
            extra={"correlation_id": request.state.request_id},
        )
        return JSONResponse(
            status_code=503,
            media_type="application/problem+json",
            headers={"Cache-Control": "no-store"},
            content={
                "type": "about:blank",
                "title": "Service unavailable",
                "status": 503,
                "detail": "Dependency unavailable",
                "request_id": request.state.request_id,
            },
        )

    @app.exception_handler(StarletteHTTPException)
    async def lifecycle_error(request: Request, error: StarletteHTTPException):
        if error.status_code == 503:
            return JSONResponse(
                status_code=503,
                media_type="application/problem+json",
                headers={**(error.headers or {}), "Cache-Control": "no-store"},
                content={
                    "type": "about:blank",
                    "title": "Service unavailable",
                    "status": 503,
                    "detail": "Dependency unavailable",
                    "request_id": request.state.request_id,
                },
            )
        if request.url.path.startswith("/api/"):
            title = {
                401: "Authentication required",
                403: "Access denied",
                404: "Resource not found",
            }.get(error.status_code, "Request failed")
            return JSONResponse(
                status_code=error.status_code,
                media_type="application/problem+json",
                headers={**(error.headers or {}), "Cache-Control": "no-store"},
                content={
                    "type": "about:blank",
                    "title": title,
                    "status": error.status_code,
                    "detail": title,
                    "request_id": request.state.request_id,
                },
            )
        return await http_exception_handler(request, error)

    @app.exception_handler(RequestValidationError)
    async def safe_validation_error(request: Request, error: RequestValidationError):
        if (
            request.url.path.startswith("/api/v1/organizations")
            or request.url.path == "/api/v1/system/status"
            or request.url.path == "/api/v1/events"
        ):
            return JSONResponse(
                status_code=422,
                media_type="application/problem+json",
                headers={"Cache-Control": "no-store"},
                content={
                    "type": "about:blank",
                    "title": "Invalid request",
                    "status": 422,
                    "detail": "Invalid request",
                    "request_id": request.state.request_id,
                },
            )
        return await request_validation_exception_handler(request, error)

    @app.exception_handler(AuthorizationDenied)
    async def authorization_error(request: Request, error: AuthorizationDenied):
        titles = {
            401: "Authentication required",
            403: "Access denied",
            404: "Resource not found",
            409: "Operation conflicts with a security invariant",
            422: "Invalid request",
            429: "Request rate exceeded",
            503: "Service unavailable",
        }
        headers = {"Cache-Control": "no-store"}
        if error.status == 429:
            headers["Retry-After"] = str(max(1, getattr(error, "retry_after", 1)))
        return JSONResponse(
            status_code=error.status,
            media_type="application/problem+json",
            headers=headers,
            content={
                "type": "about:blank",
                "title": titles[error.status],
                "status": error.status,
                "detail": titles[error.status],
                "request_id": request.state.request_id,
            },
        )

    @app.get("/api/v1/auth/me")
    def me(identity: AuthenticatedIdentity = Depends(authenticated_identity)):
        return {
            "authenticated": True,
            "subject": identity.subject,
            "issuer": identity.issuer,
            "identity_type": identity.identity_type,
        }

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
                    revision = connection.execute(
                        text("SELECT version_num FROM alembic_version")
                    ).scalar_one_or_none()
                    if revision != EXPECTED_SCHEMA_REVISION:
                        raise RuntimeError(
                            "database revision does not match application"
                        )
        except Exception:
            return JSONResponse(
                status_code=503,
                media_type="application/problem+json",
                content={
                    "type": "about:blank",
                    "title": "Service unavailable",
                    "status": 503,
                    "detail": "Database unavailable",
                    "request_id": request.state.request_id,
                },
            )
        return {"status": "ready"}

    if settings.dashboard_directory:
        from pathlib import Path
        from fastapi.responses import FileResponse
        from starlette.exceptions import HTTPException

        root = Path(settings.dashboard_directory).resolve(strict=True)
        if not root.is_dir() or not (root / "index.html").is_file():
            raise ValueError("dashboard directory requires an index.html")
        dashboard_headers = {
            "Content-Security-Policy": (
                "default-src 'self'; script-src 'self'; style-src 'self'; "
                "img-src 'self' data:; connect-src 'self'; "
                "object-src 'none'; base-uri 'self'; frame-ancestors 'none'; "
                "form-action 'self'"
            ),
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "no-referrer",
            "X-Frame-Options": "DENY",
        }

        @app.get("/{dashboard_path:path}", include_in_schema=False)
        def dashboard(dashboard_path: str):
            if (
                dashboard_path == "api"
                or dashboard_path.startswith("api/")
                or dashboard_path in {"openapi.json", "docs", "redoc"}
                or dashboard_path.startswith("docs/")
            ):
                raise HTTPException(404)
            candidate = (root / dashboard_path).resolve()
            if not candidate.is_relative_to(root):
                raise HTTPException(404)
            if candidate.is_file():
                return FileResponse(candidate, headers=dashboard_headers)
            if Path(dashboard_path).suffix:
                raise HTTPException(404)
            return FileResponse(root / "index.html", headers=dashboard_headers)

    return app
