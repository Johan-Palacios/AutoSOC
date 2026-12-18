"""Destructive security checks run only inside a newly created disposable F01 database."""
import json
import os
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import Session
from sqlalchemy.exc import DBAPIError

from database import ROOT, PRIVATE, admin_url, create_test_database, drop_test_database, migration_env, role_url, secure_database
from autosoc.database import runtime_engine
from autosoc.database_policy import OWNER, ROLES
from autosoc.persistence.models import AuditLog, DurableJob, Organization
from autosoc.persistence.work import ingest, claim, finish
from autosoc.security.internal import bootstrap, provision_user
from autosoc.security.oidc import TokenIdentity


def validate():
    database = create_test_database()
    python = str(ROOT / "apps/api/.venv/bin/python")
    engines = {}
    result = {}
    try:
        env = migration_env(database)
        subprocess.run([python, "-m", "alembic", "upgrade", "head"], cwd=ROOT / "apps/api", env=env, check=True)
        secure_database(database)
        for kind in ("api", "worker", "bootstrap"):
            engines[kind] = runtime_engine(role_url(kind, database), kind)
            with engines[kind].connect() as conn:
                identity = conn.execute(text("SELECT session_user,current_user")).one()
                assert tuple(identity) == (ROLES[kind], ROLES[kind])
                result[kind + "_effective_identity"] = list(identity)
        # Trusted fixture writer is distinct from all operational engines.
        setup = create_engine(admin_url(database), hide_parameters=True)
        org = uuid4()
        with Session(engines["bootstrap"]) as db, db.begin():
            human = TokenIdentity("https://fixture.invalid", "approved", "human", frozenset())
            bootstrap(db, human, approved_issuer=human.issuer, approved_subject=human.subject,
                      human_clients=frozenset({"human"}), organization_id=org,
                      organization_name="SYNTHETIC A4", correlation=uuid4())
        result["restricted_bootstrap"] = True
        with Session(setup) as db, db.begin():
            ingest(db, org, "synthetic-a4-durable", "HIGH", "P1", uuid4(), "synthetic-fixture")
        with Session(engines["worker"]) as db, db.begin():
            acquired = claim(db)
            assert acquired
        with Session(engines["worker"]) as db, db.begin():
            assert finish(db, *acquired)
        result["restricted_worker_claim_finish_audit"] = True
        with Session(setup) as db:
            sentinel = db.scalars(select(AuditLog).order_by(AuditLog.id)).first()
            snapshot = [(a.id, a.action, a.reason) for a in db.scalars(select(AuditLog).order_by(AuditLog.id))]
        statements = {
            "audit_update": "UPDATE audit_log SET result='changed'",
            "audit_delete": "DELETE FROM audit_log",
            "audit_truncate": "TRUNCATE audit_log",
            "audit_drop": "DROP TABLE audit_log",
            "audit_alter": "ALTER TABLE audit_log ADD COLUMN forbidden text",
            "audit_owner": "ALTER TABLE audit_log OWNER TO " + ROLES["api"],
            "audit_trigger": "ALTER TABLE audit_log DISABLE TRIGGER ALL",
            "create_table": "CREATE TABLE forbidden(id int)",
            "create_schema": "CREATE SCHEMA forbidden",
            "create_temp": "CREATE TEMP TABLE forbidden(id int)",
            "create_role": "CREATE ROLE forbidden",
            "create_database": "CREATE DATABASE forbidden",
            "set_owner": "SET ROLE " + OWNER,
            "set_migrator": "SET ROLE " + ROLES["migrator"],
            "set_superuser": "SET ROLE autosoc_f01",
            "session_authorization": "SET SESSION AUTHORIZATION autosoc_f01",
            "disable_protection": "SET session_replication_role=replica",
            "read_server_file": "SELECT pg_read_file('/etc/passwd')",
        }
        for kind in ("api", "worker"):
            for name, sql in statements.items():
                try:
                    with engines[kind].connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
                        conn.exec_driver_sql(sql)
                except DBAPIError as error:
                    assert error.orig.sqlstate == "42501"
                    result[kind + "_" + name] = "DENIED"
                else:
                    raise AssertionError(kind + " unexpectedly permitted " + name)
        for table in ("users", "memberships", "user_sessions", "identity_roles", "identity_role_grants"):
            try:
                with engines["worker"].begin() as conn:
                    conn.exec_driver_sql("SELECT * FROM " + table)
            except DBAPIError as error:
                assert error.orig.sqlstate == "42501"
                result["worker_no_" + table] = "DENIED"
            else:
                raise AssertionError("worker read identity data")
        try:
            with engines["worker"].connect() as conn:
                conn.exec_driver_sql("SELECT * FROM audit_log")
        except DBAPIError as error:
            assert error.orig.sqlstate == "42501"
            result["worker_no_audit_read"] = "DENIED"
        else:
            raise AssertionError("worker read historical audit")
        with Session(setup) as db:
            assert snapshot == [(a.id, a.action, a.reason) for a in db.scalars(select(AuditLog).order_by(AuditLog.id))]
        result["audit_rows_preserved"] = True
        # New objects are created by migrator acting explicitly as owner.
        migration = create_engine(role_url("migrator", database), hide_parameters=True)
        with migration.begin() as conn:
            assert conn.scalar(text("SELECT session_user")) == ROLES["migrator"]
            conn.exec_driver_sql("SET LOCAL ROLE " + OWNER)
            conn.exec_driver_sql("CREATE TABLE future_private(id integer)")
            conn.exec_driver_sql("CREATE SEQUENCE future_private_seq")
            conn.exec_driver_sql("CREATE FUNCTION future_private_fn() RETURNS integer LANGUAGE sql AS 'SELECT 1'")
        for kind in ("api", "worker", "bootstrap"):
            for sql in ("SELECT * FROM future_private", "SELECT nextval('future_private_seq')", "SELECT future_private_fn()"):
                try:
                    with engines[kind].connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
                        conn.exec_driver_sql(sql)
                except DBAPIError as error:
                    assert error.orig.sqlstate == "42501"
                else:
                    raise AssertionError("future object was automatically exposed")
        result["future_objects_private"] = True
        with migration.begin() as conn:
            conn.exec_driver_sql("SET LOCAL ROLE " + OWNER)
            conn.exec_driver_sql("DROP FUNCTION future_private_fn()")
            conn.exec_driver_sql("DROP SEQUENCE future_private_seq")
            conn.exec_driver_sql("DROP TABLE future_private")
        migration.dispose()
        subprocess.run([python, "-m", "alembic", "check"], cwd=ROOT / "apps/api", env=env, check=True)
        result["migrator_and_drift"] = True
        setup.dispose()
        return result
    finally:
        for engine in engines.values():
            engine.dispose()
        drop_test_database(database)


if __name__ == "__main__":
    result = validate()
    print(json.dumps(result, indent=2))
    (ROOT / "docs/phases/F01/evidence/F01-A4_DATABASE_RESULTS.json").write_text(json.dumps(result, indent=2) + "\n")
