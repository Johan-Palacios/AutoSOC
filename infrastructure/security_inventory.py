"""Inventory actual HTTP routes and reject unclassified security boundaries."""
import argparse
import json
from datetime import date
from pathlib import Path

from fastapi.routing import APIRoute

from autosoc.config import Settings
from autosoc.main import create_app
from autosoc_infra.paths import f01_private_dir

ROOT = Path(__file__).resolve().parents[1]


def flatten(routes):
    for route in routes:
        # FastAPI 0.165 retains lazy included-router wrappers.
        if hasattr(route, "original_router"):
            yield from flatten(route.original_router.routes)
        else:
            yield route


def inventory(runtime, dashboard=None):
    app = create_app(Settings(environment="development",
        database_url_file=str(f01_private_dir(ROOT) / "api.url"),
        oidc_issuer="https://localhost:58443/realms/autosoc-lab", oidc_audience="autosoc-api",
        oidc_human_clients=frozenset({"autosoc-human", "autosoc-bff"}),
        oidc_service_clients=frozenset({"autosoc-service", "autosoc-wrong"}),
        oidc_ca_file=str(runtime / "ca.pem"), bff_client_id="autosoc-bff",
        bff_client_secret_file=str(runtime / "bff-secret"), session_key_file=str(runtime / "session-key"),
        bff_redirect_uri="https://localhost:58001/api/v1/auth/callback",
        dashboard_directory=str(dashboard) if dashboard else None))
    rows = []
    for route in flatten(app.routes):
        for method in sorted(route.methods):
            permission, human, service_only = None, False, False
            if isinstance(route, APIRoute):
                for dependency in route.dependant.dependencies:
                    if getattr(dependency.call, "required_permission", None):
                        permission = dependency.call.required_permission
                        human = dependency.call.human_only
                        service_only = getattr(dependency.call, "service_only", False)
            csrf = False
            if permission:
                category = "protected operation"
                scope = ("registered service and authorized source organization" if service_only
                         else "server-resolved organization")
                authentication = ("registered OIDC service; humans and BFF sessions rejected"
                                  if service_only else "BFF human" if human
                                  else "BFF human or registered service")
                csrf = method in {"PUT", "POST", "DELETE", "PATCH"} and not service_only
            elif route.path.startswith("/api/v1/health/"):
                category, scope, authentication = "public health", "minimal health only", "public"
            elif route.path == "/api/v1/auth/me":
                category, scope, authentication = "external identity", "verified external self; no internal resource authority", "verified access token"
            elif route.path in {"/api/v1/auth/login", "/api/v1/auth/callback"}:
                category, scope = "OIDC lifecycle", "state/browser binding/PKCE/nonce; provider-required MFA"
                authentication = "public lifecycle; registration required to create internal session"
            elif route.path in {"/api/v1/auth/session", "/api/v1/auth/logout", "/api/v1/auth/context"}:
                category, scope = "internal self lifecycle", "own active internal identity"
                authentication = "BFF session or registered service" if route.path.endswith("/context") else "BFF session"
                csrf = method == "POST"
            elif route.path == "/{dashboard_path:path}" and dashboard:
                category, scope, authentication = "public dashboard assets", "static assets only; API authorization remains server-side", "public"
            else:
                assert route.path in {"/openapi.json", "/docs", "/docs/oauth2-redirect", "/redoc"}, route.path
                category, scope, authentication = "public lab documentation", "schema only; no operational data", "public lab"
            if category == "protected operation":
                public_exposure = "authentication and authorization required"
                public_justification = ("No unauthenticated operational data; each request resolves an active local identity, permission, and server-side organization/source scope."
                                        if service_only else "No unauthenticated operational data; each request resolves a local identity, permission, and server-side organization scope.")
                origin_policy = ("Exact configured BFF Origin and CSRF token required" if csrf else
                                 "Bearer access token only; registered active service and source are checked server-side" if service_only else
                                 "No Origin check for safe read; authorization is enforced server-side")
                production_restriction = ("Keep TLS, client credentials, active service/source registration, request-size limits, idempotency, and server-side organization checks."
                                          if service_only else "Keep TLS and server-side identity, permission, and organization checks; state-changing cookie requests require the exact Origin and CSRF token.")
            elif route.path == "/api/v1/auth/logout":
                public_exposure = "authenticated self-service"
                public_justification = "Only the current BFF session can revoke itself."
                origin_policy = "Exact configured BFF Origin and CSRF token required."
                production_restriction = "Keep Secure cookies, HTTPS, exact Origin, and CSRF validation."
            elif category == "OIDC lifecycle":
                public_exposure = "public OIDC browser flow"
                public_justification = "Login and provider redirects must be reachable before a local session exists; callback only creates a session for a verified, locally provisioned identity."
                origin_policy = "No Origin allowlist on redirect endpoints; validate browser binding, state, PKCE, nonce, provider MFA, and TLS."
                production_restriction = "Expose only through HTTPS and a controlled edge; apply rate limits and preserve state, browser binding, PKCE, nonce, and provider MFA validation."
            elif route.path in {"/api/v1/auth/session", "/api/v1/auth/context"}:
                public_exposure = "authenticated self-service"
                public_justification = "Returns only the current active local identity or registered service context."
                origin_policy = "No Origin check for safe reads; valid BFF session or registered service identity is required."
                production_restriction = "Keep HTTPS and Secure session cookies; do not use this context as authority supplied by a browser."
            elif category == "external identity":
                public_exposure = "verified bearer identity only"
                public_justification = "Returns verified external identity claims only and grants no local resource authority."
                origin_policy = "No Origin check; a verified bearer access token is required."
                production_restriction = "Require HTTPS and continue separating external authentication from local authorization."
            elif category == "public health":
                public_exposure = "public minimal health"
                public_justification = "Provides minimal liveness/readiness for orchestration without credentials or internal diagnostics."
                origin_policy = "No Origin check; response is deliberately minimal."
                production_restriction = "Restrict reachability at the deployment network or edge if operationally required; keep responses minimal."
            elif category == "public dashboard assets":
                public_exposure = "public static application"
                public_justification = "The static application contains no user data; API data requires an authenticated and authorized request."
                origin_policy = "Same-origin API requests; CSP restricts resource loading and framing."
                production_restriction = "Serve over HTTPS and preserve CSP, server-side authorization, Secure cookies, and CSRF checks."
            else:
                public_exposure = "public lab documentation"
                public_justification = "Makes the lab API contract discoverable; it is not required for production operation."
                origin_policy = "No Origin check; documentation and schema are public by default."
                production_restriction = "Production configuration disables /openapi.json, /docs, /docs/oauth2-redirect, and /redoc; do not expose equivalent schema endpoints."
            rows.append({"method": method, "path": route.path, "category": category,
                         "authentication": authentication, "permission": permission, "scope": scope, "csrf": csrf,
                         "origin_policy": origin_policy, "public_exposure": public_exposure,
                         "public_exposure_justification": public_justification,
                         "production_restriction": production_restriction})
    actual = {(r["method"].lower(), r["path"]) for r in rows if r["path"].startswith("/api/")}
    schema = {(method, path) for path, operations in app.openapi()["paths"].items() for method in operations}
    assert actual == schema
    protected = sum(bool(r["permission"]) for r in rows)
    app.state.engine.dispose()
    return {"date": date.today().isoformat(), "operations": rows, "api_operations": len(actual),
            "method_path_operations": len(rows), "protected_operations": protected, "unclassified": 0,
            "source": "actual recursive FastAPI dependencies cross-checked against generated OpenAPI"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runtime", type=Path)
    parser.add_argument("--dashboard", type=Path,
                        help="built dashboard directory to include the actual SPA route")
    parser.add_argument("--output", type=Path,
                        default=ROOT / "docs/phases/F01/evidence/F01-C_ROUTE_INVENTORY.json")
    args = parser.parse_args()
    data = inventory(args.runtime, args.dashboard)
    output = args.output if args.output.is_absolute() else ROOT / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(data, indent=2) + "\n")
    print(json.dumps({key: value for key, value in data.items() if key != "operations"}))

