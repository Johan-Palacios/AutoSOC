"""Restricted local identity administration: python -m autosoc.security.cli.

OS access to the database credentials and approval manifest is the authority.
Tokens are accepted exclusively on stdin and must verify before provisioning.
No web endpoint invokes this module.
"""

import argparse
import json
import sys
from pathlib import Path
from uuid import UUID, uuid4

from sqlalchemy import text
from sqlalchemy.orm import Session

from ..config import BootstrapSettings
from ..database import load_url, runtime_engine
from ..domain.access import Role
from .internal import (
    LocalAccessDenied,
    bootstrap,
    disable_identity,
    identity_audit,
    provision_ingestion_source,
    provision_service,
    provision_user,
    revoke_ingestion_source,
    revoke_sessions,
)
from .oidc import AuthenticationError, OIDCVerifier, ProviderUnavailable


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    boot = commands.add_parser("bootstrap")
    boot.add_argument(
        "--approval",
        required=True,
        type=Path,
        help="private JSON: issuer, subject, organization_id, organization_name",
    )
    for command in ("register-human", "register-service"):
        cmd = commands.add_parser(command)
        cmd.add_argument("--organization", required=True, type=UUID)
        if command == "register-human":
            cmd.add_argument("--role", required=True, choices=[str(r) for r in Role])
        else:
            cmd.add_argument("--permission", action="append", default=[])
    source = commands.add_parser("register-source")
    source.add_argument("--organization", required=True, type=UUID)
    source.add_argument("--service", required=True, type=UUID)
    source.add_argument("--source", required=True, type=UUID)
    source.add_argument("--kind", required=True)
    revoke_source = commands.add_parser("revoke-source")
    revoke_source.add_argument("--organization", required=True, type=UUID)
    revoke_source.add_argument("--source", required=True, type=UUID)
    revoke = commands.add_parser("revoke")
    revoke.add_argument("--user", required=True, type=UUID)
    revoke.add_argument(
        "--session", type=UUID, help="non-secret audit session UUID; omit to revoke all"
    )
    disable = commands.add_parser("disable")
    disable.add_argument("--identity", required=True, type=UUID)
    disable.add_argument("--kind", choices=("human", "service"), required=True)
    args = parser.parse_args()
    settings = BootstrapSettings()
    engine = runtime_engine(load_url("bootstrap"), "bootstrap")
    correlation = uuid4()
    try:
        identity = None
        if args.command in ("bootstrap", "register-human", "register-service"):
            token = sys.stdin.readline(16386).strip()
            verifier = OIDCVerifier(
                settings.oidc_issuer,
                settings.oidc_audience,
                ca_file=settings.oidc_ca_file,
                allowed_clients=settings.oidc_human_clients
                | settings.oidc_service_clients,
            )
            identity = verifier.verify_access_token(token)
        with Session(engine) as db, db.begin():
            database_role = db.scalar(text("SELECT session_user"))
            if args.command == "bootstrap":
                approval = json.loads(args.approval.read_text())
                name = approval["organization_name"]
                if not isinstance(name, str) or not name.strip() or len(name) > 150:
                    raise LocalAccessDenied("invalid_organization_name")
                result = bootstrap(
                    db,
                    identity,
                    approved_issuer=approval["issuer"],
                    approved_subject=approval["subject"],
                    human_clients=settings.oidc_human_clients,
                    organization_id=UUID(approval["organization_id"]),
                    organization_name=name,
                    correlation=correlation,
                )
            elif args.command == "register-human":
                result = provision_user(
                    db,
                    identity,
                    args.organization,
                    args.role,
                    settings.oidc_human_clients,
                    correlation,
                )
            elif args.command == "register-service":
                result = provision_service(
                    db,
                    identity,
                    args.organization,
                    args.permission,
                    settings.oidc_service_clients,
                    correlation,
                )
            elif args.command == "register-source":
                result = provision_ingestion_source(
                    db,
                    args.source,
                    args.organization,
                    args.service,
                    args.kind,
                    correlation,
                )
            elif args.command == "revoke-source":
                result = revoke_ingestion_source(
                    db, args.source, args.organization, correlation
                )
            elif args.command == "revoke":
                result = revoke_sessions(db, args.user, correlation, args.session)
            else:
                disable_identity(db, args.identity, args.kind, correlation)
                result = args.identity
        print(
            json.dumps(
                {
                    "status": "success",
                    "result": str(result),
                    "correlation_id": str(correlation),
                    "database_role": database_role,
                }
            )
        )
    except (
        LocalAccessDenied,
        AuthenticationError,
        ProviderUnavailable,
        ValueError,
        KeyError,
        OSError,
    ):
        with Session(engine) as db, db.begin():
            identity_audit(
                db,
                args.command + ".denied",
                correlation,
                result="denied",
                reason="local_operation_rejected",
            )
        print(json.dumps({"status": "denied", "correlation_id": str(correlation)}))
        return 1
    finally:
        engine.dispose()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
