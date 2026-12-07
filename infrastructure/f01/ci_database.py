"""Provision only the empty PostgreSQL instance on an ephemeral CI runner."""
import os
import stat

from sqlalchemy import create_engine, text

from database import PRIVATE, admin_url, provision_roles


def main():
    if os.environ.get("CI") != "true":
        raise SystemExit("This provisioning entry point runs only on an isolated CI runner")
    if PRIVATE.exists() and any(PRIVATE.iterdir()):
        raise SystemExit("Refusing to overwrite an existing F01 runtime")
    password = os.environ.get("AUTOSOC_CI_POSTGRES_PASSWORD", "")
    if len(password) < 24:
        raise SystemExit("A generated CI database password is required")
    PRIVATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    secret = PRIVATE / "lab.env"
    secret.write_text("AUTOSOC_POSTGRES_PASSWORD=" + password + "\n")
    secret.chmod(stat.S_IRUSR | stat.S_IWUSR)
    engine = create_engine(admin_url(), hide_parameters=True)
    with engine.connect() as conn:
        if conn.scalar(text("SELECT count(*) FROM information_schema.tables WHERE table_schema='public'")):
            raise SystemExit("CI database is not empty")
        if conn.scalar(text("SELECT count(*) FROM pg_roles WHERE rolname LIKE 'autosoc_f01_%'")):
            raise SystemExit("CI roles already exist")
    engine.dispose()
    provision_roles()
    print("CI-only database identities provisioned")


if __name__ == "__main__":
    main()
