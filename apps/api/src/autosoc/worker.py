"""Durable worker with an independent, verified least-privilege connection."""
import argparse
import json
from sqlalchemy import text
import logging
import time

from sqlalchemy.orm import sessionmaker

from autosoc.database import load_url, runtime_engine
from autosoc.persistence.work import claim, finish


def run_once(engine):
    sessions = sessionmaker(engine, expire_on_commit=False)
    with sessions.begin() as session:
        acquired = claim(session)
    if acquired is None:
        return False
    with sessions.begin() as session:
        finish(session, *acquired)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    engine = runtime_engine(load_url("worker"), "worker")
    try:
        if args.once:
            processed = run_once(engine)
            with engine.connect() as connection:
                role = connection.scalar(text("SELECT session_user"))
            print(json.dumps({"processed": processed, "database_role": role}))
            return
        while True:
            if not run_once(engine):
                time.sleep(1)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
