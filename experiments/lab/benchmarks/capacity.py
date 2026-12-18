"""Small PostgreSQL-only case latency sample at controlled arrival rates."""
from __future__ import annotations

import json
import statistics
import time
from uuid import uuid4

from psycopg import sql

from autosoc_lab.cli import EXPERIMENT_ORG, db
from autosoc_lab.contracts import LAB
from autosoc_lab.store import Store
from autosoc_lab.wazuh import normalize
from autosoc_lab.worker import step


def main():
    source = json.loads((LAB / "fixtures" / "wazuh-alert.json").read_text(encoding="utf-8"))
    target = db()
    schema = "capacity_" + uuid4().hex

    class CapacityStore(Store):
        def connect(self):
            connection = super().connect()
            connection.execute(sql.SQL("SET search_path TO {}").format(sql.Identifier(schema)))
            return connection

    with target.connect() as connection:
        connection.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
    store = CapacityStore(target.port, target.password)
    measured = []
    try:
        store.initialize()
        for rate in (1, 5, 10):
            begin = time.monotonic()
            latencies = []
            for i in range(25):
                due = begin + i / rate
                time.sleep(max(0, due - time.monotonic()))
                source["_id"] = f"capacity-{rate}-{i}"
                store.ingest(*normalize(source, EXPERIMENT_ORG, schema), synthetic=True)
                if not step(store, "create_case"):
                    raise RuntimeError("case not processed")
                latencies.append(time.monotonic() - due)
            ordered = sorted(latencies)
            measured.append({"target_aps": rate, "sample": len(latencies), "p50_s": statistics.median(ordered),
                             "p95_s": ordered[(95 * len(ordered) - 1) // 100],
                             "max_s": max(ordered), "elapsed_s": time.monotonic() - begin})
    finally:
        with target.connect() as connection:
            connection.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))
    print(json.dumps(measured, indent=2))


if __name__ == "__main__":
    main()
