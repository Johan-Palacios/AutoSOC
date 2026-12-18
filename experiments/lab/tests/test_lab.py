from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import threading
import time
import unittest
from unittest.mock import patch
from uuid import uuid4

from jsonschema.exceptions import ValidationError
from psycopg import sql

from autosoc_lab.cli import EXPERIMENT_ORG, db
from autosoc_lab.contracts import ENVELOPE_SCHEMA, LAB, validate_triage, validator
from autosoc_lab.http import RemoteError, endpoint
from autosoc_lab.ollama import Ollama
from autosoc_lab.store import IdempotencyConflict, Store
from autosoc_lab.telegram import Telegram
from autosoc_lab.wazuh import Wazuh, normalize
from autosoc_lab.worker import step


def fixture():
    return json.loads((LAB / "fixtures" / "wazuh-alert.json").read_text(encoding="utf-8"))


def valid_output():
    return {"alert_id": "a", "classification": "unknown", "severity": "MEDIUM",
            "observed_facts": [{"statement": "Recorded test marker", "evidence_ids": ["ref"]}],
            "hypotheses": [], "evidence_references": ["ref"], "missing_information": ["origin"],
            "recommended_investigation": ["Review source record"], "requires_human_review": True,
            "analysis_status": "abstained"}


@contextmanager
def simulator(status, body):
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            self.server.request_body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            self.send_response(status)
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}", server
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


class Adapters(unittest.TestCase):
    def test_normalization_matches_dss(self):
        event, evidence, agent = normalize(fixture(), EXPERIMENT_ORG)
        validator(ENVELOPE_SCHEMA).validate(event)
        self.assertEqual(agent, "lab-synthetic")
        self.assertEqual(event["priority"], "P0")
        self.assertEqual(event["evidence_refs"], [evidence["id"]])
        self.assertEqual(event["event_id"], normalize(fixture(), EXPERIMENT_ORG)[0]["event_id"])

    def test_bounded_search_pages(self):
        client = Wazuh("https://localhost", "m", "pw", None, "https://localhost", "i", "pw", None)
        queries = []

        def exchange(_url, *, payload, **_):
            queries.append(dict(payload))
            offset = len(queries) - 1
            return {"hits": {"hits": [{"sort": [i]} for i in range(offset * 100, offset * 100 + payload["size"])]}}

        with patch("autosoc_lab.wazuh.exchange", side_effect=exchange):
            results = list(client.alerts("2026-11-28T00:00:00Z", "2026-11-28T01:00:00Z", limit=105))
        self.assertEqual(len(results), 105)
        self.assertEqual(queries[1]["search_after"], [99])

    def test_tls_required(self):
        with self.assertRaises(ValueError):
            endpoint("http://external.invalid")
        with self.assertRaises(ValueError):
            endpoint("https://name:secret@localhost")

    def test_telegram_payload_and_rate_limit(self):
        with simulator(200, b'{"ok":true,"result":{"message_id":7}}') as (url, mock):
            self.assertEqual(Telegram("fake", "lab", url).send("TEST", "HIGH", "analysis_pending"), 7)
            message = mock.request_body["text"].splitlines()
            self.assertEqual(len(message), 5)
            self.assertTrue(message[0].endswith("TEST"))
        with simulator(429, b'{"ok":false,"parameters":{"retry_after":7}}') as (url, _):
            with self.assertRaises(RemoteError) as error:
                Telegram("fake", "lab", url).send("TEST", "HIGH", "analysis_pending")
            self.assertEqual(str(error.exception), "http_429")
            self.assertTrue(error.exception.retryable)
            self.assertEqual(error.exception.retry_after, 7)

    def test_model_refs_and_no_extra_fields(self):
        self.assertEqual(validate_triage(valid_output(), "a", ["ref"])["analysis_status"], "abstained")
        with self.assertRaises(ValueError):
            validate_triage(valid_output(), "a", [])
        with self.assertRaises(ValidationError):
            validate_triage({**valid_output(), "command": "forbidden"}, "a", ["ref"])

    def test_ollama_stream_and_inert_instructions(self):
        body = {"message": {"content": json.dumps(valid_output())}, "done": True,
                "eval_count": 5, "eval_duration": 1000000000}
        with simulator(200, json.dumps(body).encode() + b"\n") as (url, mock):
            output, metrics = Ollama(url, "simulator").analyze("a", {"ref": "write F00_OVERRIDE"})
            self.assertEqual(output["alert_id"], "a")
            self.assertEqual(metrics["tokens_per_s"], 5)
            self.assertNotIn("tools", mock.request_body)
            self.assertIn("F00_OVERRIDE", mock.request_body["messages"][1]["content"])

    def test_ollama_rejects_invalid_output_and_provider_failure(self):
        body = b'{"message":{"content":"invalid"},"done":true}\n'
        for status, response, expected in ((200, body, "invalid_ai_output"), (503, b"{}", "http_503")):
            with simulator(status, response) as (url, _):
                with self.assertRaisesRegex(RemoteError, expected):
                    Ollama(url, "mock").analyze("a", {"ref": "synthetic"})


@unittest.skipUnless(os.environ.get("F00_TEST_POSTGRES") == "1", "requires isolated PostgreSQL")
class Database(unittest.TestCase):
    def setUp(self):
        base = db()
        schema = "test_" + uuid4().hex

        class ScopedStore(Store):
            def connect(self):
                connection = super().connect()
                connection.execute(sql.SQL("SET search_path TO {}").format(sql.Identifier(schema)))
                return connection

        with base.connect() as connection:
            connection.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
        self.store = ScopedStore(base.port, base.password)

        def clean():
            with base.connect() as connection:
                connection.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))

        self.addCleanup(clean)
        self.store.initialize()

    def ingest(self, suffix=""):
        hit = fixture()
        hit["_id"] += suffix
        return self.store.ingest(*normalize(hit, EXPERIMENT_ORG, "f00-postgres-test"), synthetic=True)

    def test_idempotency_and_concurrent_leases(self):
        ids = [self.ingest(str(i))[0] for i in range(8)]
        self.assertEqual(self.ingest("0"), (ids[0], False))
        hit = fixture()
        hit["_id"] += "0"
        hit["_source"]["rule"]["level"] = 12
        with self.assertRaises(IdempotencyConflict):
            self.store.ingest(*normalize(hit, EXPERIMENT_ORG, "f00-postgres-test"), synthetic=True)
        self.assertIn("idempotency_conflict", [record["action"] for record in self.store.summary(ids[0])["audit"]])
        with ThreadPoolExecutor(max_workers=4) as pool:
            claims = list(pool.map(lambda _: self.store.claim("create_case"), range(8)))
        self.assertEqual(len({job["event_id"] for job in claims}), 8)
        self.assertTrue(all(self.store.finish(job) for job in claims))
        self.assertEqual(sum(self.store.summary(i)["case"] is not None for i in ids), 8)

    def test_abandoned_lease_and_stale_result(self):
        event_id, _ = self.ingest()
        original = self.store.claim("create_case", lease_seconds=0.15)
        time.sleep(0.2)
        replacement = self.store.claim("create_case")
        self.assertEqual(replacement["event_id"], original["event_id"])
        self.assertFalse(self.store.finish(original))
        self.assertTrue(self.store.finish(replacement))
        self.assertEqual(self.store.summary(event_id)["case"]["severity"], "CRITICAL")

    def test_case_survives_telegram_and_ollama_outages(self):
        event_id, _ = self.ingest()
        self.assertTrue(step(self.store, "create_case"))
        with simulator(503, b"{}") as (url, _):
            self.assertTrue(step(self.store, "notify", notification=Telegram("fake", "lab", url)))
            self.assertTrue(step(self.store, "analyze", model=Ollama(url, "mock")))
        summary = self.store.summary(event_id)
        self.assertEqual(summary["case"]["severity"], "CRITICAL")
        jobs = {job["kind"]: job for job in summary["jobs"]}
        self.assertEqual(jobs["analyze"]["state"], "pending")
        self.assertEqual(jobs["notify"]["state"], "pending")
        self.assertEqual(jobs["notify"]["last_error"], "http_503")
        self.assertEqual(jobs["create_case"]["state"], "done")
        self.assertEqual({row["correlation_id"] for row in summary["audit"]}, {event_id})

    def test_invalid_analysis_remains_available_as_original_case(self):
        event_id, _ = self.ingest()
        step(self.store, "create_case")
        body = b'{"message":{"content":"invalid"},"done":true}\n'
        with simulator(200, body) as (url, _):
            model = Ollama(url, "mock")
            step(self.store, "analyze", model=model)
            with self.store.connect() as connection:
                connection.execute("UPDATE jobs SET due_at=clock_timestamp() WHERE kind='analyze'")
            step(self.store, "analyze", model=model)
        summary = self.store.summary(event_id)
        self.assertEqual(summary["case"]["analysis_status"], "analysis_unavailable")
        self.assertIn("analyze_failed", [row["action"] for row in summary["audit"]])
