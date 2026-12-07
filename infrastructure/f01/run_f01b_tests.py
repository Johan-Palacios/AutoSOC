"""Run F01-B tests against an isolated PostgreSQL database and schema.

Requires the dedicated F01 PostgreSQL lab and the backend virtual environment.
The helper creates a uniquely named disposable database, upgrades it, applies
the operational role policy, runs pytest, then drops only that disposable DB.
"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
API = ROOT / "apps/api"
sys.path.insert(0, str(Path(__file__).resolve().parent))

from database import admin_url, create_test_database, drop_test_database, migration_env, secure_database


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--junit",
        type=Path,
        default=Path("/tmp/F01-B_TEST_RESULTS.xml"),
        help="JUnit output path (default: /tmp/F01-B_TEST_RESULTS.xml)",
    )
    parser.add_argument(
        "targets",
        nargs="*",
        default=["tests"],
        help="pytest paths; defaults to the complete API test suite",
    )
    args = parser.parse_args()
    junit = args.junit.resolve()
    junit.parent.mkdir(parents=True, exist_ok=True)
    python = API / ".venv/bin/python"
    database_name = create_test_database()
    try:
        env = migration_env(database_name)
        subprocess.run(
            [str(python), "-m", "alembic", "upgrade", "head"],
            cwd=API,
            env=env,
            check=True,
        )
        secure_database(database_name)
        env["AUTOSOC_TEST_DATABASE_URL"] = admin_url(database_name).render_as_string(
            hide_password=False
        )
        return subprocess.run(
            [
                str(python),
                "-m",
                "pytest",
                "-q",
                *args.targets,
                f"--junitxml={junit}",
            ],
            cwd=API,
            env=env,
            check=False,
        ).returncode
    finally:
        drop_test_database(database_name)


if __name__ == "__main__":
    raise SystemExit(main())
