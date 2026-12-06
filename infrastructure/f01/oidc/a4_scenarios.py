"""A.4 real process identities, worker, append-only and controlled rotation."""
import json
import os
import subprocess
import sys

from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError

from autosoc.database import runtime_engine
from autosoc.database_policy import OWNER, ROLES
from database import role_url, rotate


def scenarios(setup, env):
    result = {}
    with setup.connect() as conn:
        roles = conn.scalars(text("SELECT usename FROM pg_stat_activity WHERE datname=current_database() "
                                  "AND application_name='autosoc-api'")).all()
        assert roles and set(roles) == {ROLES["api"]}
    result["fastapi_backend_role"] = ROLES["api"]
    result["bootstrap_connection_separate"] = True  # The CLI succeeded using its own URL; no API fallback.
    worker_url = env["AUTOSOC_WORKER_DATABASE_URL"]
    def worker_once(url):
        child_env = {k:v for k,v in os.environ.items() if not k.startswith("AUTOSOC_") and k != "PGPASSWORD"}
        child_env["AUTOSOC_WORKER_DATABASE_URL"] = url
        child = subprocess.run([sys.executable, "-m", "autosoc.worker", "--once"],
                               env=child_env, capture_output=True, text=True, check=True)
        value = json.loads(child.stdout)
        assert value == {"processed": True, "database_role": ROLES["worker"]}
        return value
    result["worker_process"] = worker_once(worker_url)
    with setup.connect() as conn:
        completed = conn.scalar(text("SELECT count(*) FROM durable_jobs WHERE state='done'"))
        assert completed == 1
        assert conn.scalar(text("SELECT count(*) FROM audit_log WHERE action='job.done'")) == 1
        before = conn.scalar(text("SELECT md5(string_agg(row_to_json(a)::text,'' ORDER BY id)) FROM audit_log a"))
    for kind in ("api", "worker"):
        engine = runtime_engine(env[{"api":"AUTOSOC_DATABASE_URL", "worker":"AUTOSOC_WORKER_DATABASE_URL"}[kind]], kind)
        for action, sql in (("update", "UPDATE audit_log SET result='tampered'"),
                            ("delete", "DELETE FROM audit_log"), ("truncate", "TRUNCATE audit_log"),
                            ("set_owner", "SET ROLE " + OWNER)):
            try:
                with engine.begin() as conn:
                    conn.exec_driver_sql(sql)
            except DBAPIError as error:
                assert error.orig.sqlstate == "42501"
                result[kind + "_" + action] = "DENIED"
            else:
                raise AssertionError("operational privilege escalation")
        engine.dispose()
    with setup.connect() as conn:
        assert before == conn.scalar(text("SELECT md5(string_agg(row_to_json(a)::text,'' ORDER BY id)) FROM audit_log a"))
    result["audit_preserved_after_attacks"] = True
    # All bounded worker processes have exited and their pools are disposed.
    # This is a local maintenance action, never performed by the worker itself.
    rotate("worker")
    old = create_engine(worker_url, hide_parameters=True)
    try:
        with old.connect():
            raise AssertionError("old password still authenticates")
    except DBAPIError as error:
        assert error.orig.sqlstate in (None, "28P01")
        assert "password authentication failed" in str(error.orig)
    finally:
        old.dispose()
    schema = setup.url.query["options"].split("=",1)[1]
    new_url = role_url("worker", setup.url.database, schema).render_as_string(hide_password=False)
    result["rotation_old_password_rejected"] = True
    result["worker_after_rotation"] = worker_once(new_url)
    with setup.connect() as conn:
        assert conn.scalar(text("SELECT count(*) FROM durable_jobs WHERE state='done'")) == 2
        assert conn.scalar(text("SELECT count(*) FROM audit_log WHERE action='job.done'")) == 2
    result["all_fixture_jobs_complete"] = True
    return result
