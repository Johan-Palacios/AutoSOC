"""F01 checks with dedicated migration and operational identities; no admin fallback."""
import argparse
import os
import subprocess
import sys
from pathlib import Path

from database import ROOT, admin_url, create_test_database, drop_test_database, migration_env, secure_database

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lab", action="store_true")
    parser.add_argument("--junit", type=Path)
    args = parser.parse_args()
    if not args.lab:
        parser.error("use --lab for isolated F01 regression; direct migrations use their own credential")
    database = create_test_database()
    try:
        env = migration_env(database)
        for arguments in (["alembic", "upgrade", "head"], ["alembic", "check"]):
            subprocess.run([sys.executable, "-m", *arguments], cwd=ROOT / "apps/api", env=env, check=True)
        secure_database(database)
        env["AUTOSOC_TEST_DATABASE_URL"] = admin_url(database).render_as_string(hide_password=False)
        options = ["--junitxml=" + str(args.junit.resolve())] if args.junit else []
        subprocess.run([sys.executable, "-m", "pytest", "-q", "tests", *options],
                       cwd=ROOT / "apps/api", env=env, check=True)
    finally:
        drop_test_database(database)

if __name__ == "__main__":
    main()
