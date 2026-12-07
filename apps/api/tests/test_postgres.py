import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, event, select, text
from sqlalchemy.orm import Session

from autosoc.persistence.models import (
    Base,
    DurableJob,
    Incident,
    Organization,
    OutboxEvent,
)
from autosoc.persistence.work import IdempotencyConflict, claim, finish, ingest

URL = os.getenv("AUTOSOC_TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="dedicated PostgreSQL URL is required")


@pytest.fixture
def db():
    schema = "test_" + uuid4().hex
    admin = create_engine(URL)
    with admin.begin() as connection:
        connection.execute(text(f'CREATE SCHEMA "{schema}"'))
    engine = create_engine(URL)

    @event.listens_for(engine, "connect")
    def set_search_path(dbapi_connection, _):
        with dbapi_connection.cursor() as cursor:
            cursor.execute(f'SET search_path TO "{schema}"')
        dbapi_connection.commit()

    Base.metadata.create_all(engine)
    from autosoc.database_policy import apply_policy
    from autosoc.database import runtime_engine
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "infrastructure/f01"))
    from database import role_url

    with engine.begin() as conn:
        apply_policy(conn, schema)
    engine.api_url = role_url("api", engine.url.database, schema)
    engine.api_engine = runtime_engine(engine.api_url, "api")
    engine.worker_engine = runtime_engine(
        role_url("worker", engine.url.database, schema), "worker"
    )
    engine.bootstrap_engine = runtime_engine(
        role_url("bootstrap", engine.url.database, schema), "bootstrap"
    )
    organization = uuid4()
    with Session(engine) as session, session.begin():
        session.add(Organization(id=organization, name="test"))
    try:
        yield engine, organization
    finally:
        engine.api_engine.dispose()
        engine.worker_engine.dispose()
        engine.bootstrap_engine.dispose()
        engine.dispose()
        with admin.begin() as connection:
            connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
        admin.dispose()


def test_transaction_and_replay(db):
    engine, organization = db
    correlation = uuid4()
    with Session(engine) as session, session.begin():
        first, inserted = ingest(
            session, organization, "synthetic-1", "CRITICAL", "P0", correlation, "test"
        )
        assert inserted
    with Session(engine) as session, session.begin():
        second, inserted = ingest(
            session, organization, "synthetic-1", "CRITICAL", "P0", correlation, "test"
        )
        assert first == second and not inserted
    with (
        pytest.raises(IdempotencyConflict),
        Session(engine) as session,
        session.begin(),
    ):
        ingest(session, organization, "synthetic-1", "LOW", "P3", correlation, "test")
    with Session(engine) as session:
        assert session.scalar(select(Incident).where(Incident.alert_id == first))
        assert session.scalar(
            select(OutboxEvent).where(OutboxEvent.organization_id == organization)
        )


def test_workers_cannot_claim_same_job(db):
    engine, organization = db
    with Session(engine) as session, session.begin():
        ingest(session, organization, "workers", "HIGH", "P1", uuid4(), "test")

    def take(_):
        with Session(engine.worker_engine) as session, session.begin():
            return claim(session)

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(take, range(2)))
    claimed = [row for row in results if row]
    assert len({row[0] for row in claimed}) == len(claimed)
    assert claimed


def test_lease_fencing_and_recovery(db):
    engine, organization = db
    with Session(engine) as session, session.begin():
        ingest(session, organization, "lease", "HIGH", "P1", uuid4(), "test")
    with Session(engine.worker_engine) as session, session.begin():
        old = claim(session)
        job = session.get(DurableJob, old[0])
        job.lease_until = datetime.now(timezone.utc) - timedelta(seconds=1)
    with Session(engine.worker_engine) as session, session.begin():
        new = claim(session)
        assert new[0] == old[0] and new[1] != old[1]
        assert not finish(session, *old)
        assert finish(session, *new)


def test_rollback_does_not_publish(db):
    engine, organization = db
    with Session(engine) as session:
        ingest(session, organization, "rolled-back", "HIGH", "P1", uuid4(), "test")
        session.rollback()
    with Session(engine) as session:
        assert (
            session.scalar(
                select(OutboxEvent).where(OutboxEvent.organization_id == organization)
            )
            is None
        )
