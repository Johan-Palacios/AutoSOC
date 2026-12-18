"""Privileged test coordination; never imported by the API process."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from database import admin_url, role_url
from autosoc.database_policy import OWNER, apply_policy

from sqlalchemy import create_engine
from sqlalchemy.engine import make_url


def scoped_environment(schema, environment):
    admin = create_engine(admin_url(), hide_parameters=True, pool_pre_ping=True)
    with admin.begin() as conn:
        quote = conn.dialect.identifier_preparer.quote
        conn.exec_driver_sql("CREATE SCHEMA " + quote(schema) + " AUTHORIZATION " + quote(OWNER))
    setup_url = admin_url().update_query_dict({"options": "-csearch_path=" + schema})
    setup = create_engine(setup_url, hide_parameters=True, pool_pre_ping=True)
    env = dict(environment)
    for kind, key in (("api", "AUTOSOC_DATABASE_URL"), ("migrator", "AUTOSOC_MIGRATION_DATABASE_URL"),
                      ("bootstrap", "AUTOSOC_BOOTSTRAP_DATABASE_URL"), ("worker", "AUTOSOC_WORKER_DATABASE_URL")):
        env.pop(key + "_FILE", None)
        env[key] = role_url(kind, schema=schema).render_as_string(hide_password=False)
    return admin, setup, env


def grant_schema(admin, schema):
    with admin.begin() as conn:
        apply_policy(conn, schema)


def child_environment(env, kind):
    key = {"api": "AUTOSOC_DATABASE_URL", "bootstrap": "AUTOSOC_BOOTSTRAP_DATABASE_URL",
           "worker": "AUTOSOC_WORKER_DATABASE_URL"}[kind]
    return {k: v for k, v in env.items()
            if ("DATABASE_URL" not in k or k in (key, key + "_FILE")) and k != "PGPASSWORD"}
