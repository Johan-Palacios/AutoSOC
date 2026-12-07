from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from autosoc.persistence.models import AuditLog, DurableJob
from autosoc.persistence.work import claim, ingest
from test_postgres import db as db, pytestmark as pytestmark


def test_abandoned_job_reaches_terminal_state(db):
    engine, organization = db
    with Session(engine) as session, session.begin():
        ingest(session, organization, "abandoned", "HIGH", "P1", uuid4(), "test")
    for _ in range(3):
        with Session(engine.worker_engine) as session, session.begin():
            acquired = claim(session)
            assert acquired
            job = session.get(DurableJob, acquired[0])
            job.lease_until = datetime.now(timezone.utc) - timedelta(seconds=1)
    with Session(engine.worker_engine) as session, session.begin():
        assert claim(session) is None
        job = session.get(DurableJob, acquired[0])
        assert job.state == "failed"
        assert job.last_error == "lease_expired"
    with Session(engine) as session:
        assert session.scalar(select(AuditLog).where(AuditLog.action == "job.failed"))
