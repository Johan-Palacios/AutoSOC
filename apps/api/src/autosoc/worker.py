"""Process one durable outbox job without external dependencies."""
import logging
import time

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from autosoc.config import Settings
from autosoc.persistence.work import claim, finish


def main():
    logging.basicConfig(level=logging.INFO)
    settings = Settings()
    engine = create_engine(settings.database_url, pool_pre_ping=True)
    sessions = sessionmaker(engine, expire_on_commit=False)
    while True:
        with sessions.begin() as session:
            acquired = claim(session)
        if acquired is None:
            time.sleep(1)
            continue
        with sessions.begin() as session:
            finish(session, *acquired)


if __name__ == "__main__":
    main()
