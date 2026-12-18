"""Minimal transactional inbox, case registry, and leased PostgreSQL outbox."""
from __future__ import annotations

from uuid import uuid4

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from .contracts import ENVELOPE_SCHEMA, LAB, validator


class IdempotencyConflict(Exception):
    pass


class Store:
    def __init__(self, port, password):
        self.port = port
        self.password = password

    def connect(self):
        return psycopg.connect(host="127.0.0.1", port=self.port, dbname="autosoc_f00",
                               user="autosoc_f00", password=self.password, connect_timeout=5, row_factory=dict_row)

    def initialize(self):
        with self.connect() as connection:
            connection.execute((LAB / "postgres" / "schema.sql").read_text(encoding="utf-8"))

    @staticmethod
    def audit(connection, event_id, action):
        connection.execute(
            """INSERT INTO audit (event_id, correlation_id, action)
               SELECT event_id, (envelope->>'correlation_id')::uuid, %s FROM inbox WHERE event_id = %s""",
            (action, event_id),
        )

    def ingest(self, envelope, evidence, agent_id, *, synthetic=False):
        validator(ENVELOPE_SCHEMA).validate(envelope)
        source = envelope["source"]
        identity = (envelope["organization_id"], source["id"], source["external_id"])
        event_id = envelope["event_id"]
        conflict = False
        with self.connect() as connection:
            inserted = connection.execute(
                """INSERT INTO inbox (event_id, organization_id, connector_id, external_id, source_hash,
                                      envelope, evidence, synthetic)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
                   ON CONFLICT (organization_id, connector_id, external_id) DO NOTHING
                   RETURNING event_id""",
                (event_id, *identity, evidence["sha256"], Jsonb(envelope), Jsonb(evidence), synthetic),
            ).fetchone()
            if inserted:
                connection.execute("INSERT INTO assets VALUES (%s,%s,%s) ON CONFLICT DO NOTHING", (*identity[:2], agent_id))
                connection.execute("INSERT INTO jobs (event_id, kind) VALUES (%s, 'create_case')", (event_id,))
                self.audit(connection, event_id, "event_received")
            else:
                prior = connection.execute(
                    """SELECT event_id, source_hash FROM inbox
                       WHERE organization_id=%s AND connector_id=%s AND external_id=%s""", identity
                ).fetchone()
                event_id = str(prior["event_id"])
                conflict = prior["source_hash"] != evidence["sha256"]
                self.audit(connection, event_id, "idempotency_conflict" if conflict else "event_replayed")
        if conflict:
            raise IdempotencyConflict("source identity already has a different payload")
        return event_id, bool(inserted)

    def claim(self, kind, *, lease_seconds=150, event_id=None):
        token = uuid4()
        with self.connect() as connection:
            return connection.execute(
                """WITH next_job AS (
                       SELECT job_id FROM jobs WHERE kind = %s AND
                         (%s::uuid IS NULL OR event_id = %s::uuid) AND
                         ((state='pending' AND due_at <= clock_timestamp()) OR
                          (state='leased' AND lease_until <= clock_timestamp()))
                       ORDER BY due_at, job_id FOR UPDATE SKIP LOCKED LIMIT 1
                   )
                   UPDATE jobs SET state='leased', attempts=attempts+1, lease_token=%s,
                                   lease_until=clock_timestamp()+ %s * interval '1 second'
                   FROM next_job, inbox
                   WHERE jobs.job_id=next_job.job_id AND inbox.event_id=jobs.event_id
                   RETURNING jobs.job_id, jobs.event_id, jobs.kind, jobs.attempts, jobs.lease_token,
                             inbox.envelope, inbox.evidence, inbox.synthetic""",
                (kind, event_id, event_id, token, lease_seconds),
            ).fetchone()

    def finish(self, job, *, output=None, receipt=None, error=None, retry_delay=None):
        event_id, kind = job["event_id"], job["kind"]
        state = "pending" if retry_delay is not None else "failed" if error else "done"
        with self.connect() as connection:
            current = connection.execute(
                """UPDATE jobs SET state=%s, due_at=clock_timestamp()+%s*interval '1 second',
                                   last_error=%s, lease_until=NULL, lease_token=NULL
                   WHERE job_id=%s AND lease_token=%s AND lease_until>clock_timestamp()
                   RETURNING job_id""",
                (state, retry_delay or 0, error, job["job_id"], job["lease_token"]),
            ).fetchone()
            if not current:
                return False
            if kind == "create_case" and state == "done":
                severity = job["envelope"]["payload"]["normalized_severity"]
                connection.execute("INSERT INTO cases (incident_id,severity) VALUES (%s,%s)", (event_id, severity))
                connection.execute("INSERT INTO jobs (event_id,kind) VALUES (%s,'analyze'),(%s,'notify')", (event_id,event_id))
            if kind == "analyze" and state != "pending":
                connection.execute(
                    "UPDATE cases SET analysis=%s, analysis_status=%s WHERE incident_id=%s",
                    (Jsonb(output) if output is not None else None,
                     "analysis_complete" if output is not None else "analysis_unavailable", event_id),
                )
            self.audit(connection, event_id, f"{kind}_{state}")
            if receipt is not None:
                self.audit(connection, event_id, f"notification_receipt_{int(receipt)}")
        return True

    def summary(self, event_id):
        with self.connect() as connection:
            case = connection.execute(
                "SELECT severity,analysis_status FROM cases WHERE incident_id=%s", (event_id,)
            ).fetchone()
            jobs = connection.execute(
                "SELECT kind,state,attempts,last_error FROM jobs WHERE event_id=%s ORDER BY kind", (event_id,)
            ).fetchall()
            audit = connection.execute(
                "SELECT correlation_id::text,action FROM audit WHERE event_id=%s ORDER BY audit_id", (event_id,)
            ).fetchall()
        return {"event_id": str(event_id), "case": case, "jobs": jobs, "audit": audit}
