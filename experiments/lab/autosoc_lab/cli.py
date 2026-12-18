"""Explicit entry points for the experimental F00 lab."""

from __future__ import annotations

import argparse
import json
import os
import secrets
from uuid import UUID

from jsonschema.exceptions import ValidationError
from psycopg import Error as DatabaseError

from .contracts import LAB, runtime_dir
from .http import RemoteError
from .ollama import Ollama
from .store import IdempotencyConflict, Store
from .telegram import Telegram
from .wazuh import Wazuh, normalize
from .worker import step

ENV_FILE = runtime_dir() / "lab.env"
EXPERIMENT_ORG = "a0000000-0000-4000-8000-000000000001"


def env(key, default=None):
    return os.environ.get(key) or file_env().get(key) or default


def file_env():
    if not ENV_FILE.exists():
        return {}
    return dict(
        line.split("=", 1)
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines()
        if line and not line.startswith("#") and "=" in line
    )


def init_env():
    ENV_FILE.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if ENV_FILE.exists():
        return {"environment": "existing"}
    text = (LAB / ".env.example").read_text(encoding="utf-8")
    text = text.replace(
        "F00_POSTGRES_PASSWORD=", "F00_POSTGRES_PASSWORD=" + secrets.token_hex(32), 1
    )
    fd = os.open(ENV_FILE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as output:
        output.write(text)
    return {"environment": "created"}


def db():
    password = env("F00_POSTGRES_PASSWORD")
    if not password:
        raise ValueError("F00 PostgreSQL password is missing. Run init-env.")
    return Store(int(env("F00_DB_PORT", "55432")), password)


def model():
    return Ollama(
        "http://127.0.0.1:" + env("F00_OLLAMA_PORT", "51143"),
        env("F00_OLLAMA_MODEL", "qwen3:4b-instruct-2507-q4_K_M"),
    )


def wazuh():
    keys = tuple(
        f"F00_{system}_{field}"
        for system in ("MANAGER", "INDEXER")
        for field in ("URL", "USER", "PASSWORD", "CA")
    )
    settings = [env(key) for key in keys]
    if not all(settings):
        raise ValueError(
            "configure both Wazuh read-only identities and their trusted CA files"
        )
    return Wazuh(*settings)


def run(args):
    command = args.command
    if command == "init-env":
        return init_env()
    if command == "runtime-dir":
        return str(runtime_dir())
    if command == "wazuh-inventory":
        inventory = wazuh().inventory()
        return {
            name: len(data.get("affected_items", []))
            for name, data in inventory.items()
        }
    if command == "telegram-test":
        token, chat_id = env("F00_TELEGRAM_TOKEN"), env("F00_TELEGRAM_CHAT_ID")
        if not args.authorized or not token or not chat_id:
            raise ValueError(
                "explicit authorization and local Telegram credentials are required"
            )
        message = Telegram(token, chat_id).send(
            "SYNTHETIC-001", "HIGH", "analysis_pending"
        )
        return {"telegram_message_id": message}
    store = db()
    if command == "db-init":
        store.initialize()
        return {"database": "initialized"}
    if command == "ingest-fixture":
        hit = json.loads(
            (LAB / "fixtures" / "wazuh-alert.json").read_text(encoding="utf-8")
        )
        hit["_id"] += "-" + args.run_id
        event, added = store.ingest(
            *normalize(hit, EXPERIMENT_ORG, "fixture-f00"), synthetic=True
        )
        return {"event_id": event, "inserted": added}
    if command == "ingest-wazuh":
        return {
            "events": [
                store.ingest(*normalize(hit, EXPERIMENT_ORG))[0]
                for hit in wazuh().alerts(args.since, args.until, limit=args.limit)
            ]
        }
    if command == "worker":
        simulator = (
            Telegram("f00-mock", "f00-mock", args.telegram_simulator)
            if args.telegram_simulator
            else None
        )
        if simulator and not args.telegram_simulator.startswith(
            ("http://127.0.0.1:", "http://localhost:")
        ):
            raise ValueError("the simulator must be a local HTTP endpoint")
        ai = model() if args.ollama else None
        processed = 0
        for kind in ("create_case", "notify", "analyze"):
            for _ in range(args.limit):
                if not step(store, kind, model=ai, notification=simulator):
                    break
                processed += 1
        return {"jobs_processed": processed}
    return store.summary(UUID(args.event_id))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("init-env", "runtime-dir", "db-init", "wazuh-inventory"):
        commands.add_parser(command)
    fixture = commands.add_parser("ingest-fixture")
    fixture.add_argument("--run-id", required=True)
    ingest = commands.add_parser("ingest-wazuh")
    ingest.add_argument("--since", required=True)
    ingest.add_argument("--until", required=True)
    ingest.add_argument("--limit", type=int, default=100)
    worker = commands.add_parser("worker")
    worker.add_argument("--ollama", action="store_true")
    worker.add_argument("--telegram-simulator")
    worker.add_argument(
        "--limit", type=int, choices=range(1, 101), default=20, metavar="1-100"
    )
    status = commands.add_parser("status")
    status.add_argument("event_id")
    telegram = commands.add_parser("telegram-test")
    telegram.add_argument("--authorized", action="store_true")
    args = parser.parse_args()
    try:
        print(json.dumps(run(args), indent=2))
    except (ValidationError, DatabaseError):
        parser.exit(1, "Validation failed or the lab database is unavailable.\n")
    except (RemoteError, IdempotencyConflict, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
