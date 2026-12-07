"""Durable worker with an independent, verified least-privilege connection."""

import argparse
import json
from sqlalchemy import text
import logging
import time

from sqlalchemy.orm import sessionmaker

from autosoc.database import load_url, runtime_engine
from autosoc.persistence.schema_revision import EXPECTED_SCHEMA_REVISION
from autosoc.persistence.work import claim, execute_claim


def run_once(engine, *, handler=None, lease_seconds=60, max_attempts=3):
    sessions = sessionmaker(engine, expire_on_commit=False)
    with sessions.begin() as session:
        acquired = claim(
            session, lease_seconds=lease_seconds, max_attempts=max_attempts
        )
    if acquired is None:
        return False
    with sessions.begin() as session:
        processed = execute_claim(
            session, *acquired, max_attempts=max_attempts, handler=handler
        )
    return processed


def positive_count(value):
    count = int(value)
    if not 1 <= count <= 10000:
        raise argparse.ArgumentTypeError("drain count must be between 1 and 10000")
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--once", action="store_true")
    mode.add_argument(
        "--drain",
        type=positive_count,
        metavar="MAX_JOBS",
        help="process up to MAX_JOBS durable work items, then exit",
    )
    mode.add_argument(
        "--health",
        action="store_true",
        help="check worker DB identity and schema readiness",
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    engine = runtime_engine(load_url("worker"), "worker")
    try:
        if args.health:
            with engine.connect() as connection:
                role = connection.scalar(text("SELECT session_user"))
                revision = connection.scalar(
                    text("SELECT version_num FROM alembic_version")
                )
            ready = revision == EXPECTED_SCHEMA_REVISION
            print(
                json.dumps(
                    {
                        "status": "ready" if ready else "not_ready",
                        "database_role": role,
                        "schema_revision": revision,
                    }
                )
            )
            return 0 if ready else 1
        if args.once:
            processed = run_once(engine)
            with engine.connect() as connection:
                role = connection.scalar(text("SELECT session_user"))
                revision = connection.scalar(
                    text("SELECT version_num FROM alembic_version")
                )
            print(
                json.dumps(
                    {
                        "processed": processed,
                        "database_role": role,
                        "schema_revision": revision,
                    }
                )
            )
            return
        if args.drain:
            processed = 0
            while processed < args.drain and run_once(engine):
                processed += 1
            with engine.connect() as connection:
                role = connection.scalar(text("SELECT session_user"))
                revision = connection.scalar(
                    text("SELECT version_num FROM alembic_version")
                )
            print(
                json.dumps(
                    {
                        "processed": processed,
                        "database_role": role,
                        "schema_revision": revision,
                    }
                )
            )
            return
        while True:
            if not run_once(engine):
                time.sleep(1)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
