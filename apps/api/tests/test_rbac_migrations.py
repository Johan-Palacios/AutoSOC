"""RBAC migration preserves withdrawals and guards unsafe rollback."""
import os
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

URL = os.getenv("AUTOSOC_TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="dedicated PostgreSQL URL required")


def test_catalog_withdrawals_and_null_role_rollback_guard(monkeypatch):
    admin = create_engine(URL)
    schema = "rbac_migration_" + uuid4().hex
    with admin.begin() as conn:
        conn.execute(text('CREATE SCHEMA "' + schema + '"'))
    url = make_url(URL).update_query_dict({"options": "-csearch_path=" + schema})
    monkeypatch.setenv("AUTOSOC_DATABASE_URL", url.render_as_string(hide_password=False))
    engine = create_engine(url)
    try:
        cfg = Config("alembic.ini")
        command.upgrade(cfg, "0002")
        with engine.begin() as conn:
            conn.execute(text("INSERT INTO identity_roles(name) VALUES ('Administrator')"))
            conn.execute(text("INSERT INTO identity_permissions(name) VALUES ('cases:read')"))
            # Existing catalog with the grant intentionally absent.
        command.upgrade(cfg, "head")
        with engine.begin() as conn:
            assert conn.scalar(text("SELECT count(*) FROM identity_role_grants WHERE role='Administrator' "
                                    "AND permission='cases:read'")) == 0
            org, uid = uuid4(), uuid4()
            conn.execute(text("INSERT INTO organizations(id,name) VALUES (:id,'synthetic')"), {"id": org})
            conn.execute(text("INSERT INTO users(id,issuer,subject,active) VALUES (:id,'https://test','test',true)"),
                         {"id": uid})
            conn.execute(text("INSERT INTO memberships(user_id,organization_id,role) VALUES (:u,:o,NULL)"),
                         {"u": uid, "o": org})
        with pytest.raises(RuntimeError, match="revocation state"):
            command.downgrade(cfg, "0002")
        with engine.connect() as conn:
            assert conn.scalar(text("SELECT version_num FROM alembic_version")) == "0003"
            assert conn.scalar(text("SELECT role FROM memberships")) is None
    finally:
        engine.dispose()
        with admin.begin() as conn:
            conn.execute(text('DROP SCHEMA "' + schema + '" CASCADE'))
        admin.dispose()
