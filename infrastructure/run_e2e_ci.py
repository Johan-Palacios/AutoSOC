"""Run the real Keycloak/PostgreSQL/MFA/Playwright E2E in a disposable lab.

All Docker projects, volumes, credentials, certificates, and browser fixtures are
created under a unique temporary runtime and removed on exit.
"""
import json
import os
import shutil
import socket
import subprocess
import tempfile
import uuid
from pathlib import Path

from autosoc_infra.paths import f01_tool_cache

ROOT = Path(__file__).resolve().parents[1]
PG_IMAGE = os.environ.get(
    "F01_E2E_POSTGRES_IMAGE",
    "postgres:17.12-bookworm@sha256:1eff563f6c868b9b433566e9f3cf6e5c79fbd3b95bf70ec7277d376cdbfc50d7",
)
KEYCLOAK_IMAGE = os.environ.get(
    "F01_E2E_KEYCLOAK_IMAGE",
    "quay.io/keycloak/keycloak:26.8.2-5@sha256:0b4b4b816b16e81ffaac5d1db0860e8ec41a490e8d28b1a0a8493d8dd34e8ab4",
)


def free_ports(count):
    # Holding reservations until the complete set is known prevents this
    # allocator from returning the same ephemeral port more than once.
    sockets = []
    try:
        for _ in range(count):
            sock = socket.socket()
            sock.bind(("127.0.0.1", 0))
            sockets.append(sock)
        return [sock.getsockname()[1] for sock in sockets]
    finally:
        for sock in sockets:
            sock.close()


def compose(args, timeout=240):
    result = subprocess.run(["docker", "compose", *args], timeout=timeout,
                            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    if result.returncode:
        message = (result.stderr or "").lower()
        if "port is already allocated" in message or "address already in use" in message:
            category = "loopback port collision"
        elif "unhealthy" in message or "health check" in message:
            category = "service health check failed"
        elif "pull access denied" in message or "manifest unknown" in message:
            category = "pinned image unavailable"
        else:
            category = "compose startup failed"
        raise RuntimeError(f"isolated Compose {category} (exit {result.returncode})")


def main():
    tag = "autosoc-f01-ci-" + uuid.uuid4().hex[:10]
    runtime = Path(tempfile.mkdtemp(prefix=tag + "-"))
    runtime.chmod(0o700)
    private = runtime / "private"
    private.mkdir(mode=0o700)
    pg_file = runtime / "postgres-compose.json"
    pg_port, idp_port, api_port, callback_port = free_ports(4)
    db_password = uuid.uuid4().hex + uuid.uuid4().hex
    pg_file.write_text(json.dumps({"name": tag + "-pg", "services": {"postgres": {
        "image": PG_IMAGE,
        "environment": {"POSTGRES_DB": "autosoc_f01", "POSTGRES_USER": "autosoc_f01",
                        "POSTGRES_PASSWORD": db_password},
        "ports": [f"127.0.0.1:{pg_port}:5432"],
        "healthcheck": {"test": ["CMD-SHELL", "pg_isready -h 127.0.0.1 -U autosoc_f01 -d autosoc_f01"],
                        "interval": "5s", "timeout": "3s", "retries": 24},
    }}}), encoding="utf-8")
    pg_file.chmod(0o600)
    pg_args = ["-p", tag + "-pg", "-f", str(pg_file)]
    env = dict(os.environ)
    env.update(CI="true", AUTOSOC_CI_POSTGRES_PASSWORD=db_password,
               AUTOSOC_F01_PRIVATE_DIR=str(private), AUTOSOC_F01_PG_HOST="127.0.0.1",
               AUTOSOC_F01_PG_PORT=str(pg_port), AUTOSOC_F01_PG_USER="autosoc_f01",
               AUTOSOC_F01_PG_DATABASE="autosoc_f01")
    issuer = f"https://localhost:{idp_port}/realms/autosoc-lab"
    api_base = f"https://localhost:{api_port}"
    callback = f"http://127.0.0.1:{callback_port}/callback"
    try:
        compose([*pg_args, "up", "-d", "--wait", "--wait-timeout", "180"])
        python = Path(env.get("F01_E2E_PYTHON", ROOT / "apps/api/.venv/bin/python")).absolute()
        if not python.is_file():
            raise RuntimeError("the locked API virtual environment is required for F01 E2E")
        env["F01_E2E_PYTHON"] = str(python)
        if not env.get("F01_E2E_NODE"):
            node = shutil.which("node")
            if node:
                env["F01_E2E_NODE"] = node
        if not env.get("F01_E2E_CERTUTIL"):
            certutil = shutil.which("certutil") or str(
                f01_tool_cache(ROOT) / "nss-tools/extracted/usr/bin/certutil"
            )
            if not Path(certutil).is_file():
                raise RuntimeError("NSS certutil is required for the isolated browser CA profile")
            env["F01_E2E_CERTUTIL"] = certutil
        subprocess.run([str(python), str(ROOT / "infrastructure/ci_database.py")],
                       cwd=ROOT, env=env, check=True, stdout=subprocess.DEVNULL)
        subprocess.run([str(python), str(ROOT / "infrastructure/oidc/prepare.py"),
                        str(runtime), "--image", KEYCLOAK_IMAGE, "--project-name", tag + "-idp",
                        "--keycloak-port", str(idp_port), "--callback-uri", callback],
                       cwd=ROOT, env=env, check=True, stdout=subprocess.DEVNULL)
        idp_args = ["-p", tag + "-idp", "-f", str(runtime / "compose.json")]
        compose([*idp_args, "up", "-d", "--wait", "--wait-timeout", "300"], timeout=360)
        env.update(AUTOSOC_OIDC_ISSUER=issuer, AUTOSOC_OIDC_SERVER=f"https://localhost:{idp_port}",
                   AUTOSOC_OIDC_CALLBACK_URI=callback, AUTOSOC_E2E_API_BASE=api_base,
                   AUTOSOC_E2E_API_HOST="127.0.0.1", AUTOSOC_E2E_API_PORT=str(api_port),
                   AUTOSOC_BFF_REDIRECT_URI=api_base + "/api/v1/auth/callback")
        subprocess.run([str(python), str(ROOT / "infrastructure/oidc/configure_bff.py"),
                        str(runtime), "--security"], cwd=ROOT, env=env, check=True,
                       stdout=subprocess.DEVNULL)
        subprocess.run([str(python), str(ROOT / "infrastructure/oidc/verify_dashboard.py"),
                        str(runtime)], cwd=ROOT, env=env, check=True)
        print(json.dumps({"e2e": "passed", "services": ["postgres", "keycloak", "api", "worker", "playwright"],
                          "ports": "loopback-only", "runtime": "disposable"}))
    finally:
        for args in (locals().get("idp_args"), pg_args):
            if args:
                subprocess.run(["docker", "compose", *args, "down", "--volumes", "--remove-orphans"],
                               check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        shutil.rmtree(runtime, ignore_errors=True)


if __name__ == "__main__":
    main()
