"""Claim one disposable F01 job with the worker role, then exit without cleanup."""
import json
import os

from sqlalchemy.orm import Session

from autosoc.database import load_url, runtime_engine
from autosoc.persistence.work import claim


engine = runtime_engine(load_url("worker"), "worker")
with Session(engine) as session, session.begin():
    acquired = claim(session, lease_seconds=3)
if acquired is None:
    print(json.dumps({"claimed": False}), flush=True)
    os._exit(2)
print(json.dumps({"claimed": True, "job_id": str(acquired[0]), "lease_seconds": 3}), flush=True)
# The process exits abruptly after the lease commit, leaving recovery to a new worker.
os._exit(0)
