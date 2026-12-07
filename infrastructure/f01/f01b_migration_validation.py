"""Read-only validation of F01-B migration and preservation of the F01 baseline."""
import argparse
import json

from sqlalchemy import create_engine, text

from backup_database import snapshots
from database import PRIVATE, admin_url


def validate(expected_revision=None):
    before = json.loads((PRIVATE / "f01b-pre-0004" / "before.json").read_text())
    engine = create_engine(admin_url(), hide_parameters=True, pool_pre_ping=True)
    try:
        with engine.connect() as connection:
            revision = connection.scalar(text("SELECT version_num FROM alembic_version"))
            tables = ("organizations", "branches", "users", "service_identities", "audit_log",
                      "security_alerts", "incidents", "ingest_receipts", "outbox_events",
                      "durable_jobs", "durable_effects")
            counts = {table: connection.scalar(
                text("SELECT count(*) FROM " + connection.dialect.identifier_preparer.quote(table)))
                for table in tables
                if connection.scalar(text("SELECT to_regclass(:name)"), {"name": "public." + table})}
            states = dict(connection.execute(text(
                "SELECT state,count(*) FROM durable_jobs GROUP BY state ORDER BY state")).all())
        current = snapshots(engine)
        audit_unchanged = current["audit_snapshot"] == before["audit_snapshot"]
        jobs_unchanged = current["jobs_snapshot"] == before["jobs_snapshot"]
        if not audit_unchanged or not jobs_unchanged:
            raise RuntimeError("pre-migration audit or job records changed")
        if expected_revision and revision != expected_revision:
            raise RuntimeError("unexpected F01 schema revision")
        return {"database_scope": "dedicated F01 PostgreSQL", "revision": revision,
                "counts": counts, "job_states": states,
                "historical_audit_unchanged": audit_unchanged,
                "preexisting_jobs_unchanged": jobs_unchanged,
                "preexisting_audit_rows": before["audit_snapshot"][0]["rows"],
                "preexisting_job_rows": before["jobs_snapshot"][0]["rows"]}
    finally:
        engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expect-revision")
    args = parser.parse_args()
    print(json.dumps(validate(args.expect_revision), indent=2))
