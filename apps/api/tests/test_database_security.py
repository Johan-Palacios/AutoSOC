"""Real direct logins. Setup/inspection alone use the maintenance fixture."""

from uuid import uuid4

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from autosoc.database import load_url, runtime_engine
from autosoc.database_policy import ROLES
from autosoc.persistence.models import AuditLog, Membership
from autosoc.persistence.work import audit
from test_postgres import db as db, pytestmark as pytestmark

DENIED = {
    "update_audit": "UPDATE audit_log SET result='tampered'",
    "delete_audit": "DELETE FROM audit_log",
    "truncate_audit": "TRUNCATE audit_log",
    "drop_audit": "DROP TABLE audit_log",
    "alter_audit": "ALTER TABLE audit_log ADD COLUMN forbidden text",
    "owner_audit": "ALTER TABLE audit_log OWNER TO autosoc_f01_api",
    "disable_trigger": "ALTER TABLE audit_log DISABLE TRIGGER ALL",
    "create_table": "CREATE TABLE forbidden(id int)",
    "create_schema": "CREATE SCHEMA forbidden",
    "create_temp": "CREATE TEMP TABLE forbidden(id int)",
    "create_role": "CREATE ROLE autosoc_f01_forbidden",
    "assume_owner": "SET ROLE autosoc_f01_owner",
    "assume_migrator": "SET ROLE autosoc_f01_migrator",
    "assume_bootstrap": "SET ROLE autosoc_f01_bootstrap",
    "assume_superuser": "SET ROLE autosoc_f01",
    "session_auth": "SET SESSION AUTHORIZATION autosoc_f01",
    "replica_mode": "SET session_replication_role=replica",
    "server_files": "SELECT pg_read_file('/etc/passwd')",
    "sequence": "SELECT nextval('bootstrap_state_id_seq')",
    "create_definer": "CREATE FUNCTION forbidden_fn() RETURNS integer LANGUAGE sql SECURITY DEFINER AS 'SELECT 1'",
    "default_acl": "ALTER DEFAULT PRIVILEGES FOR ROLE autosoc_f01_owner GRANT SELECT ON TABLES TO PUBLIC",
}


@pytest.mark.parametrize(
    "statement",
    [
        "SELECT payload FROM outbox_events",
        "SELECT lease_token FROM durable_jobs",
        "SELECT last_error FROM durable_jobs",
    ],
)
def test_api_queue_projection_excludes_sensitive_columns(db, statement):
    setup, _ = db
    with pytest.raises(DBAPIError) as denied:
        with setup.api_engine.begin() as conn:
            conn.exec_driver_sql(statement)
    assert denied.value.orig.sqlstate == "42501"


@pytest.mark.parametrize("kind", ["api", "worker"])
@pytest.mark.parametrize("operation", list(DENIED))
def test_operational_denials(db, kind, operation):
    setup, org = db
    correlation = uuid4()
    with Session(setup) as session, session.begin():
        audit(session, org, "synthetic-test", "historical", uuid4(), correlation)
    engine = getattr(setup, kind + "_engine")
    with pytest.raises(DBAPIError) as denied:
        with engine.begin() as connection:
            connection.exec_driver_sql(DENIED[operation])
    assert denied.value.orig.sqlstate == "42501"
    with Session(setup) as session:
        row = session.scalar(
            select(AuditLog).where(AuditLog.correlation_id == correlation)
        )
        assert row.action == "historical" and row.result == "success"


@pytest.mark.parametrize("kind", ["api", "worker"])
def test_create_database_without_transaction_mask(db, kind):
    setup, _ = db
    engine = getattr(setup, kind + "_engine")
    with pytest.raises(DBAPIError) as denied:
        with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
            conn.exec_driver_sql("CREATE DATABASE autosoc_f01_test_forbidden")
    assert denied.value.orig.sqlstate == "42501"


@pytest.mark.parametrize("kind", ["api", "worker"])
def test_effective_user_and_flags(db, kind):
    setup, _ = db
    with getattr(setup, kind + "_engine").connect() as conn:
        assert tuple(conn.execute(text("SELECT session_user,current_user")).one()) == (
            ROLES[kind],
            ROLES[kind],
        )
        assert not any(
            conn.execute(
                text(
                    "SELECT rolsuper,rolcreaterole,rolcreatedb,rolreplication,rolbypassrls "
                    "FROM pg_roles WHERE rolname=current_user"
                )
            ).one()
        )


@pytest.mark.parametrize("kind", ["api", "worker"])
def test_append_insert_and_conflict_update_denied(db, kind):
    setup, org = db
    engine = getattr(setup, kind + "_engine")
    identifier, correlation = uuid4(), uuid4()
    with Session(engine) as session, session.begin():
        audit(session, org, kind, "append.allowed", identifier, correlation)
    with Session(setup) as session:
        event_id = session.scalar(
            select(AuditLog.id).where(AuditLog.correlation_id == correlation)
        )
    with pytest.raises(DBAPIError) as denied:
        with engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO audit_log(id,actor_id,actor_type,action,result,correlation_id) "
                    "VALUES (:id,'test','service','overwrite','success',:c) ON CONFLICT(id) "
                    "DO UPDATE SET action='overwrite'"
                ),
                {"id": event_id, "c": uuid4()},
            )
    assert denied.value.orig.sqlstate == "42501"
    with Session(setup) as session:
        assert session.get(AuditLog, event_id).action == "append.allowed"


@pytest.mark.parametrize("kind", ["api", "worker"])
def test_grant_without_option_does_not_change_acl(db, kind):
    setup, _ = db

    def acl():
        with setup.connect() as conn:
            return conn.scalar(
                text(
                    "SELECT relacl::text FROM pg_class WHERE oid='audit_log'::regclass"
                )
            )

    before = acl()
    with getattr(setup, kind + "_engine").begin() as conn:
        conn.exec_driver_sql("GRANT UPDATE ON audit_log TO PUBLIC")
    assert acl() == before


@pytest.mark.parametrize(
    "table",
    [
        "users",
        "memberships",
        "user_sessions",
        "identity_roles",
        "identity_role_grants",
        "audit_log",
    ],
)
def test_worker_cannot_read_identity_or_audit(db, table):
    setup, _ = db
    with pytest.raises(DBAPIError) as denied:
        with setup.worker_engine.connect() as conn:
            conn.exec_driver_sql("SELECT * FROM " + table)
    assert denied.value.orig.sqlstate == "42501"


def test_bootstrap_login_without_ddl_or_audit_read(db):
    setup, org = db
    from autosoc.security.internal import provision_user
    from autosoc.security.oidc import TokenIdentity

    with Session(setup.bootstrap_engine) as session, session.begin():
        provision_user(
            session,
            TokenIdentity("https://fixture.invalid", "new-user", "human", frozenset()),
            org,
            "SOC Analyst",
            frozenset({"human"}),
            uuid4(),
        )
    with setup.bootstrap_engine.connect() as conn:
        assert conn.scalar(text("SELECT session_user")) == ROLES["bootstrap"]
    with pytest.raises(DBAPIError):
        with setup.bootstrap_engine.connect() as conn:
            conn.execute(text("SELECT * FROM audit_log"))


def test_runtime_rejects_admin_credentials(db):
    setup, _ = db
    with pytest.raises(ValueError, match="identity"):
        runtime_engine(setup.url, "api")
    with pytest.raises(ValueError, match="identity"):
        runtime_engine(setup.url, "worker")


def test_missing_worker_credential_has_no_api_fallback(monkeypatch):
    monkeypatch.delenv("AUTOSOC_WORKER_DATABASE_URL", raising=False)
    monkeypatch.delenv("AUTOSOC_WORKER_DATABASE_URL_FILE", raising=False)
    monkeypatch.setenv("AUTOSOC_DATABASE_URL", "postgresql+psycopg://do-not-use")
    with pytest.raises(ValueError, match="process-specific"):
        load_url("worker")


def test_failed_audit_insert_rolls_back_role_change(db, tmp_path):
    from fastapi.testclient import TestClient
    from cryptography.fernet import Fernet
    from autosoc.config import Settings
    from autosoc.main import create_app
    from autosoc.security.internal import provision_user
    from autosoc.security.oidc import TokenIdentity
    from autosoc.security.routes import CSRF
    from test_sessions_http import login, IDENTITY

    setup, org = db
    secret, key = tmp_path / "secret", tmp_path / "key"
    secret.write_text("x" * 48)
    key.write_bytes(Fernet.generate_key())
    settings = Settings(
        environment="test",
        database_url=setup.api_url.render_as_string(hide_password=False),
        oidc_issuer=IDENTITY.issuer,
        oidc_audience="api",
        oidc_human_clients=frozenset({"bff"}),
        bff_client_id="bff",
        bff_client_secret_file=str(secret),
        session_key_file=str(key),
        bff_redirect_uri="https://testserver/api/v1/auth/callback",
    )
    with Session(setup.bootstrap_engine) as session, session.begin():
        provision_user(
            session, IDENTITY, org, "Administrator", frozenset({"bff"}), uuid4()
        )
        target = provision_user(
            session,
            TokenIdentity(IDENTITY.issuer, "target", "bff", frozenset()),
            org,
            "SOC Analyst",
            frozenset({"bff"}),
            uuid4(),
        )
    app = create_app(settings)
    app.state.bff.authorize_url = (
        lambda state, nonce, challenge: "https://issuer.test/auth?state=" + state
    )
    app.state.bff.exchange = lambda *args: IDENTITY
    with TestClient(app, base_url="https://testserver") as http:
        login(http)
        with setup.begin() as conn:
            conn.exec_driver_sql("REVOKE INSERT ON audit_log FROM autosoc_f01_api")
        response = http.put(
            f"/api/v1/organizations/{org}/users/{target}/role",
            json={"role": "Auditor"},
            headers={
                "Origin": "https://testserver",
                "X-CSRF-Token": http.cookies.get(CSRF),
            },
        )
        assert response.status_code == 503
        with Session(setup) as session:
            assert session.get(Membership, (target, org)).role == "SOC Analyst"


@pytest.mark.parametrize(
    "statement",
    [
        "INSERT INTO users(id,issuer,subject,active) VALUES ('00000000-0000-0000-0000-000000000001','https://test','worker',true)",
        "UPDATE users SET active=false",
        "UPDATE memberships SET role='Administrator'",
        "UPDATE user_sessions SET revoked_at=now()",
        "UPDATE identity_role_grants SET permission='roles:manage'",
        "DELETE FROM identity_permissions",
    ],
)
def test_worker_cannot_write_identity_catalog_or_sessions(db, statement):
    setup, _ = db
    with pytest.raises(DBAPIError) as denied:
        with setup.worker_engine.begin() as conn:
            conn.exec_driver_sql(statement)
    assert denied.value.orig.sqlstate == "42501"


@pytest.mark.parametrize(
    "statement",
    [
        "INSERT INTO users(id,issuer,subject,active) VALUES ('00000000-0000-0000-0000-000000000002','https://test','api',true)",
        "UPDATE users SET active=false",
        "UPDATE identity_role_grants SET permission='roles:manage'",
    ],
)
def test_api_cannot_provision_users_or_edit_global_matrix(db, statement):
    setup, _ = db
    with pytest.raises(DBAPIError) as denied:
        with setup.api_engine.begin() as conn:
            conn.exec_driver_sql(statement)
    assert denied.value.orig.sqlstate == "42501"
