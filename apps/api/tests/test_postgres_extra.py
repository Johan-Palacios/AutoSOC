from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from autosoc.persistence.models import DurableJob, Incident, OutboxEvent
from autosoc.persistence.work import claim, finish, ingest
from test_postgres import db as db, pytestmark as pytestmark


def test_concurrent_duplicate_ingestion(db):
    engine, organization = db

    def submit(_):
        with Session(engine) as session, session.begin():
            return ingest(
                session, organization, "same-source", "CRITICAL", "P0", uuid4(), "test"
            )

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(submit, range(2)))
    assert results[0][0] == results[1][0]
    assert sorted(item[1] for item in results) == [False, True]
    with Session(engine) as session:
        assert len(session.scalars(select(Incident)).all()) == 1
        assert len(session.scalars(select(OutboxEvent)).all()) == 1


def test_retry_then_terminal_failure(db):
    engine, organization = db
    with Session(engine) as session, session.begin():
        ingest(session, organization, "failure", "HIGH", "P1", uuid4(), "test")
    for attempt in range(1, 4):
        with Session(engine.worker_engine) as session, session.begin():
            acquired = claim(session)
            assert acquired
            assert finish(
                session, *acquired, error="network_unavailable", retryable=True
            )
            job = session.get(DurableJob, acquired[0])
            assert job.attempts == attempt
            assert job.state == ("failed" if attempt == 3 else "pending")
            if attempt < 3:
                job.due_at = datetime.now(timezone.utc) - timedelta(seconds=1)
