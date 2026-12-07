"""Private F01 backup and restoration verification. Never restores persistent data."""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from sqlalchemy import create_engine, text

from database import (
    PRIVATE,
    CONTAINER,
    admin_url,
    create_test_database,
    drop_test_database,
    migration_env,
    secure_database,
)


def snapshots(engine):
    with engine.connect() as conn:
        return {name: [dict(conn.execute(text(
            "SELECT count(*) AS rows,md5(coalesce(string_agg(row_to_json(x)::text,'' ORDER BY x.id),'')) AS digest "
            "FROM " + table + " x")).mappings().one())]
                for name, table in (("audit_snapshot", "audit_log"), ("jobs_snapshot", "durable_jobs"))
                if conn.scalar(text("SELECT to_regclass(:n)"), {"n": table})}


def backup(directory):
    directory.mkdir(mode=0o700, parents=True, exist_ok=False)
    engine = create_engine(admin_url(), hide_parameters=True)
    data = snapshots(engine)
    with engine.connect() as conn:
        data["roles"] = [dict(r) for r in conn.execute(text(
            "SELECT rolname,rolsuper,rolcreaterole,rolcreatedb,rolcanlogin,rolreplication,rolbypassrls FROM pg_roles")).mappings()]
        data["owners"] = [dict(r) for r in conn.execute(text(
            "SELECT c.relname,pg_get_userbyid(c.relowner) AS owner,c.relacl FROM pg_class c "
            "JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public'")).mappings()]
    (directory/"before.json").write_text(json.dumps(data, default=str, indent=2))
    env = dict(os.environ, PGPASSWORD=admin_url().password)
    with (directory/"database.dump").open("wb") as stream:
        subprocess.run(["docker","exec","-i","-e","PGPASSWORD",CONTAINER,"pg_dump","-h","127.0.0.1",
                        "-U","autosoc_f01","-d","autosoc_f01","-Fc"],env=env,stdout=stream,check=True)
    with (directory/"pg_hba.conf").open("wb") as stream:
        subprocess.run(["docker","exec",CONTAINER,"cat","/var/lib/postgresql/data/pg_hba.conf"],stdout=stream,check=True)
    for path in directory.iterdir():
        path.chmod(0o600)
    engine.dispose()


def verify(directory):
    name = create_test_database()
    try:
        env = dict(os.environ, PGPASSWORD=admin_url().password)
        with (directory/"database.dump").open("rb") as stream:
            subprocess.run(["docker","exec","-i","-e","PGPASSWORD",CONTAINER,"pg_restore","--exit-on-error",
                            "--no-owner","--role=autosoc_f01_owner","-h","127.0.0.1",
                            "-U","autosoc_f01","-d",name],
                           stdin=stream,env=env,check=True)
        engine = create_engine(admin_url(name), hide_parameters=True)
        before = json.loads((directory/"before.json").read_text())
        actual = snapshots(engine)
        for key, value in actual.items():
            if value != before[key]:
                raise RuntimeError("restoration data mismatch")
        # The backup may predate the current policy source. Bring only this
        # disposable restored database to head before replaying current grants.
        migrated = subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"],
                                  cwd=Path(__file__).resolve().parents[2] / "apps/api",
                                  env=migration_env(name), text=True, capture_output=True)
        if migrated.returncode:
            diagnostic = "\n".join((migrated.stderr or "").splitlines()[-8:])
            diagnostic = re.sub(r"(?i)postgres(?:ql)?[^\s]+", "<database-url>", diagnostic)
            raise RuntimeError("disposable restored database migration failed: " + diagnostic)
        secure_database(name)
        secure_database(name)
        engine.dispose()
        return {"restoration":"PASSED","data_preserved":True,"policy_reapplication":True}
    finally:
        drop_test_database(name)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=PRIVATE/"a4-backup")
    parser.add_argument("--verify", action="store_true")
    args=parser.parse_args()
    directory=args.directory.resolve()
    if not directory.is_relative_to(PRIVATE.resolve()):
        parser.error("backups must stay in the ignored private F01 runtime")
    if args.verify:
        print(json.dumps(verify(directory)))
    else:
        backup(directory)
        print("Private backup created; no secret/data payload printed.")
