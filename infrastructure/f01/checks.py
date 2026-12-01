"""Reproducible F01 API checks against the isolated development PostgreSQL.

Pass the database URL in a private environment, or use --lab to read the
existing ignored infrastructure/f01/.runtime/lab.env. Never prints credentials.
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lab", action="store_true")
    parser.add_argument("--junit", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    env = os.environ.copy()
    if args.lab:
        password = (root / "infrastructure/f01/.runtime/lab.env").read_text().strip().split("=", 1)[1]
        env["AUTOSOC_DATABASE_URL"] = "postgresql+psycopg://autosoc_f01:" + password + "@127.0.0.1:55433/autosoc_f01"
    if not env.get("AUTOSOC_DATABASE_URL"):
        parser.error("provide a private F01 AUTOSOC_DATABASE_URL or --lab")
    env["AUTOSOC_TEST_DATABASE_URL"] = env["AUTOSOC_DATABASE_URL"]
    api = root / "apps/api"
    for arguments in (["alembic", "upgrade", "head"], ["alembic", "check"]):
        subprocess.run([sys.executable, "-m", *arguments], cwd=api, env=env, check=True)
    options = ["--junitxml=" + str(args.junit.resolve())] if args.junit else []
    subprocess.run([sys.executable, "-m", "pytest", "-q", "tests", *options],
                   cwd=api, env=env, check=True)


if __name__ == "__main__":
    main()
