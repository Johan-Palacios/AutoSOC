"""Migration cycle on a new disposable PostgreSQL schema; never F01 data."""

import os
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import make_url

from autosoc.persistence.models import Base

URL = os.getenv("AUTOSOC_TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="dedicated PostgreSQL URL required")


def test_migrations_order_downgrade_and_schema_drift(monkeypatch):
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "infrastructure/f01"))
    from database import role_url

    admin = create_engine(URL)
    schema = "migration_test_" + uuid4().hex
    with admin.begin() as connection:
        connection.execute(
            text('CREATE SCHEMA "' + schema + '" AUTHORIZATION autosoc_f01_owner')
        )
    scoped = make_url(URL).update_query_dict({"options": "-csearch_path=" + schema})
    monkeypatch.setenv(
        "AUTOSOC_MIGRATION_DATABASE_URL",
        role_url("migrator", admin.url.database, schema).render_as_string(
            hide_password=False
        ),
    )
    engine = create_engine(scoped)
    try:
        cfg = Config("alembic.ini")
        command.upgrade(cfg, "0001")
        with engine.begin() as connection:
            connection.execute(
                text("INSERT INTO organizations(id,name) VALUES (:id,'preserved')"),
                {"id": uuid4()},
            )
        command.upgrade(cfg, "head")
        with engine.connect() as connection:
            assert (
                connection.scalar(text("SELECT version_num FROM alembic_version"))
                == "0004"
            )
            assert connection.scalar(text("SELECT count(*) FROM organizations")) == 1
            differences = compare_metadata(
                MigrationContext.configure(connection, opts={"compare_type": True}),
                Base.metadata,
            )
            assert differences == []
        command.downgrade(cfg, "0001")
        assert "user_sessions" not in inspect(engine).get_table_names()
        command.upgrade(cfg, "head")
        with engine.connect() as connection:
            assert connection.scalar(text("SELECT count(*) FROM organizations")) == 1
    finally:
        engine.dispose()
        with admin.begin() as connection:
            connection.execute(text('DROP SCHEMA "' + schema + '" CASCADE'))
        admin.dispose()
