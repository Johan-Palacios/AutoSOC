"""Process-specific connection loading and runtime privilege validation."""

import os
import stat
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.engine import make_url

from .database_policy import ROLES


class DatabaseSecurityError(RuntimeError):
    """A physical connection violates the configured operational boundary."""


VARIABLES = {
    "api": "AUTOSOC_DATABASE_URL",
    "worker": "AUTOSOC_WORKER_DATABASE_URL",
    "migrator": "AUTOSOC_MIGRATION_DATABASE_URL",
    "bootstrap": "AUTOSOC_BOOTSTRAP_DATABASE_URL",
}


def load_url(kind, *, value=None, path=None):
    name = VARIABLES[kind]
    if value is None and path is None:
        value, path = os.environ.get(name), os.environ.get(name + "_FILE")
    if value and path:
        raise ValueError("configure exactly one database credential source")
    if path:
        secret = Path(path)
        if os.name == "posix" and stat.S_IMODE(secret.stat().st_mode) & 0o077:
            raise ValueError("database secret file permissions must be private")
        value = secret.read_text(encoding="utf-8").strip()
    if not value:
        raise ValueError("process-specific database credentials are required")
    if os.environ.get("AUTOSOC_ENVIRONMENT") == "production":
        parsed = make_url(value)
        if (
            parsed.get_backend_name() != "postgresql"
            or parsed.query.get("sslmode") != "verify-full"
        ):
            raise ValueError("production requires full database TLS verification")
    return value


def verify_connection(connection, kind):
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT session_user,current_user,r.rolsuper,r.rolcreaterole,r.rolcreatedb,"
            "r.rolreplication,r.rolbypassrls FROM pg_roles r WHERE r.rolname=current_user"
        )
        row = cursor.fetchone()
        if (
            row is None
            or row[0] != ROLES[kind]
            or row[1] != ROLES[kind]
            or any(row[2:])
        ):
            raise DatabaseSecurityError("database identity is not permitted")
        if kind == "migrator":
            connection.commit()
            return
        cursor.execute(
            "SELECT EXISTS(SELECT 1 FROM pg_auth_members WHERE member=(SELECT oid FROM pg_roles WHERE rolname=current_user))"
        )
        if cursor.fetchone()[0]:
            raise DatabaseSecurityError(
                "runtime role must not inherit or assume other roles"
            )
        cursor.execute(
            "SELECT n FROM unnest(current_schemas(false)) n WHERE n<>'pg_catalog' LIMIT 1"
        )
        schema = cursor.fetchone()
        if not schema:
            raise DatabaseSecurityError("operational schema unavailable")
        schema = schema[0]
        cursor.execute(
            "SELECT has_schema_privilege(current_user,%s,'CREATE'),"
            "has_database_privilege(current_user,current_database(),'CREATE'),"
            "has_database_privilege(current_user,current_database(),'TEMP')",
            (schema,),
        )
        if any(cursor.fetchone()):
            raise DatabaseSecurityError("runtime DDL privileges are forbidden")
        cursor.execute(
            "SELECT EXISTS(SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace "
            "WHERE n.nspname=%s AND c.relowner=(SELECT oid FROM pg_roles WHERE rolname=current_user))",
            (schema,),
        )
        if cursor.fetchone()[0]:
            raise DatabaseSecurityError("runtime object ownership is forbidden")
        cursor.execute(
            "SELECT has_table_privilege(current_user,format('%%I.audit_log',%s::text),"
            "'UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER,MAINTAIN')",
            (schema,),
        )
        if cursor.fetchone()[0]:
            raise DatabaseSecurityError(
                "historical audit mutation privileges are forbidden"
            )
    connection.commit()


def runtime_engine(url, kind, **options):
    parsed = make_url(url)
    if parsed.get_backend_name() == "sqlite":
        raise ValueError("runtime database must be PostgreSQL")
    if parsed.username != ROLES[kind]:
        raise ValueError("database identity is not permitted")
    engine = create_engine(
        url,
        pool_pre_ping=True,
        hide_parameters=True,
        connect_args={"application_name": "autosoc-" + kind},
        **options,
    )

    @event.listens_for(engine, "connect")
    def check(dbapi_connection, _):
        try:
            verify_connection(dbapi_connection, kind)
        except Exception:
            dbapi_connection.rollback()
            raise DatabaseSecurityError("database security validation failed") from None

    return engine
