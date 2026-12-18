"""Local F01 database maintenance. Secrets never appear in command arguments."""
import argparse
import json
import os
import secrets
import subprocess
from pathlib import Path
from uuid import uuid4

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from psycopg import sql

from autosoc.database_policy import OWNER, ROLES, apply_policy
from autosoc_infra.paths import f01_private_dir

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = f01_private_dir(ROOT)
CONTAINER = "autosoc-f01-postgres-1"


def admin_url(database="autosoc_f01"):
    password = (PRIVATE / "lab.env").read_text().strip().split("=", 1)[1]
    host = os.environ.get("AUTOSOC_F01_PG_HOST", "127.0.0.1")
    port = os.environ.get("AUTOSOC_F01_PG_PORT", "55433")
    user = os.environ.get("AUTOSOC_F01_PG_USER", "autosoc_f01")
    name = os.environ.get("AUTOSOC_F01_PG_DATABASE", database)
    return make_url(f"postgresql+psycopg://{user}@{host}:{port}/{name}").set(password=password)


def role_url(kind, database="autosoc_f01", schema="public"):
    value = make_url((PRIVATE / (kind + ".url")).read_text().strip()).set(database=database)
    return value.update_query_dict({"options": "-csearch_path=" + schema})


def provision_roles():
    PRIVATE.mkdir(mode=0o700, exist_ok=True)
    PRIVATE.chmod(0o700)
    engine = create_engine(admin_url(), hide_parameters=True)
    pending = {}
    with engine.begin() as conn:
        raw = conn.connection.driver_connection
        for name, login in [(OWNER, False)] + [(r, True) for r in ROLES.values()]:
            exists = conn.scalar(text("SELECT oid FROM pg_roles WHERE rolname=:n"), {"n": name})
            if exists:
                comment = conn.scalar(text("SELECT shobj_description(oid,'pg_authid') FROM pg_roles WHERE rolname=:n"), {"n": name})
                if comment != "AutoSOC F01 security policy v1":
                    raise RuntimeError("unmanaged role collision; operator review required")
            else:
                raw.execute(sql.SQL("CREATE ROLE {} {} NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS NOINHERIT").format(
                    sql.Identifier(name), sql.SQL("LOGIN" if login else "NOLOGIN")))
                raw.execute(sql.SQL("COMMENT ON ROLE {} IS 'AutoSOC F01 security policy v1'").format(sql.Identifier(name)))
        raw.execute(sql.SQL("GRANT {} TO {} WITH INHERIT FALSE, SET TRUE, ADMIN FALSE").format(
            sql.Identifier(OWNER), sql.Identifier(ROLES["migrator"])))
        for kind, name in ROLES.items():
            path = PRIVATE / (kind + ".url")
            if not path.exists():
                password = secrets.token_urlsafe(36)
                raw.execute(sql.SQL("ALTER ROLE {} PASSWORD {}").format(sql.Identifier(name), sql.Literal(password)))
                value = admin_url().set(username=name, password=password)
                pending[path] = value.render_as_string(hide_password=False)
            raw.execute(sql.SQL("ALTER ROLE {} SET search_path=public").format(sql.Identifier(name)))
    for path, value in pending.items():
        write_secret(path, value)
    engine.dispose()


def write_secret(path, value):
    temporary = path.with_name(path.name + ".new-" + uuid4().hex)
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "w") as stream:
        stream.write(value)
    temporary.chmod(0o600)
    temporary.replace(path)


def rotate(kind):
    path = PRIVATE / (kind + ".url")
    previous = make_url(path.read_text().strip())
    password = secrets.token_urlsafe(36)
    engine = create_engine(admin_url(), hide_parameters=True)
    try:
        with engine.begin() as conn:
            conn.connection.driver_connection.execute(sql.SQL("ALTER ROLE {} PASSWORD {}").format(
                sql.Identifier(ROLES[kind]), sql.Literal(password)))
        candidate = previous.set(password=password)
        probe = create_engine(candidate, hide_parameters=True)
        try:
            with probe.connect() as conn:
                if conn.scalar(text("SELECT session_user")) != ROLES[kind]:
                    raise RuntimeError("rotation identity mismatch")
        finally:
            probe.dispose()
        write_secret(path, candidate.render_as_string(hide_password=False))
    except Exception:
        with engine.begin() as conn:
            conn.connection.driver_connection.execute(sql.SQL("ALTER ROLE {} PASSWORD {}").format(
                sql.Identifier(ROLES[kind]), sql.Literal(previous.password)))
        raise RuntimeError("credential rotation rolled back") from None
    finally:
        engine.dispose()


def secure_database(database="autosoc_f01", schema="public"):
    if database != "autosoc_f01" and not database.startswith("autosoc_f01_test_"):
        raise ValueError("only an F01 database is permitted")
    if database == "autosoc_f01" and not (PRIVATE/"a4-backup/database.dump").is_file():
        raise RuntimeError("a verified private backup is required before persistent hardening")
    engine = create_engine(admin_url(database), hide_parameters=True)
    with engine.begin() as conn:
        q = conn.dialect.identifier_preparer.quote
        conn.exec_driver_sql(f"ALTER DATABASE {q(database)} OWNER TO {q(OWNER)}")
        conn.exec_driver_sql(f"REVOKE ALL ON DATABASE {q(database)} FROM PUBLIC")
        for role in ROLES.values():
            conn.exec_driver_sql(f"GRANT CONNECT ON DATABASE {q(database)} TO {q(role)}")
        apply_policy(conn, schema)
    engine.dispose()


def create_test_database():
    name = "autosoc_f01_test_" + uuid4().hex
    engine = create_engine(admin_url(), isolation_level="AUTOCOMMIT", hide_parameters=True)
    with engine.connect() as conn:
        q = conn.dialect.identifier_preparer.quote
        conn.exec_driver_sql(f"CREATE DATABASE {q(name)} OWNER {q(OWNER)}")
    engine.dispose()
    secure_database(name)
    return name


def drop_test_database(name):
    if not name.startswith("autosoc_f01_test_") or len(name) != len("autosoc_f01_test_") + 32:
        raise ValueError("refusing to remove a non-test database")
    engine = create_engine(admin_url(), isolation_level="AUTOCOMMIT", hide_parameters=True)
    with engine.connect() as conn:
        q = conn.dialect.identifier_preparer.quote
        conn.exec_driver_sql(f"DROP DATABASE {q(name)} WITH (FORCE)")
    engine.dispose()


def migration_env(database, schema="public"):
    env = {k: v for k, v in os.environ.items() if "DATABASE_URL" not in k and k != "PGPASSWORD"}
    env["AUTOSOC_MIGRATION_DATABASE_URL"] = role_url("migrator", database, schema).render_as_string(hide_password=False)
    env.pop("AUTOSOC_MIGRATION_DATABASE_URL_FILE", None)
    return env


def harden_hba():
    """Keep an authenticated maintenance connection while replacing trust rules."""
    backup = PRIVATE / "a4-backup/pg_hba.conf"
    if not backup.exists():
        raise RuntimeError("configuration backup is required first")
    engine = create_engine(admin_url(), hide_parameters=True)
    with engine.connect() as conn:
        previous = subprocess.check_output(["docker", "exec", CONTAINER, "cat", "/var/lib/postgresql/data/pg_hba.conf"])
        lines = previous.decode().splitlines()
        changed = []
        for line in lines:
            fields = line.split()
            if fields and not fields[0].startswith("#") and "trust" in fields:
                fields[fields.index("trust")] = "scram-sha-256"
                line = "\t".join(fields)
            changed.append(line)
        candidate = ("\n".join(changed) + "\n").encode()
        try:
            subprocess.run(["docker", "exec", "-i", CONTAINER, "sh", "-c",
                            "cat > /var/lib/postgresql/data/pg_hba.conf"], input=candidate, check=True)
            errors = conn.scalar(text("SELECT count(*) FROM pg_hba_file_rules WHERE error IS NOT NULL"))
            if errors:
                raise RuntimeError("invalid authentication configuration")
            conn.execute(text("SELECT pg_reload_conf()"))
            conn.commit()
            check = create_engine(admin_url(), hide_parameters=True)
            with check.connect() as probe:
                probe.execute(text("SELECT 1"))
            check.dispose()
        except Exception:
            subprocess.run(["docker", "exec", "-i", CONTAINER, "sh", "-c",
                            "cat > /var/lib/postgresql/data/pg_hba.conf"], input=previous, check=True)
            conn.execute(text("SELECT pg_reload_conf()"))
            conn.commit()
            raise RuntimeError("authentication change rolled back") from None
    engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("provision", "apply", "harden-hba", "rotate"))
    parser.add_argument("--kind", choices=tuple(ROLES), default="worker")
    args = parser.parse_args()
    try:
        if args.action == "provision":
            provision_roles()
        elif args.action == "apply":
            secure_database()
        elif args.action == "harden-hba":
            harden_hba()
        else:
            rotate(args.kind)
    except Exception:
        raise SystemExit("F01 database maintenance failed; inspect privately, never publish credentials") from None
    print(json.dumps({"action": args.action, "status": "success"}))
