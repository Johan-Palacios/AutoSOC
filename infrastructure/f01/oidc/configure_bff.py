"""Configure only the BFF client using a short-lived official recovery admin.

Stops this lab's Keycloak node before offline bootstrap; preserves H2 and realm.
Deletes temporary administrative client after provisioning. No tokens printed.
"""
import argparse
import json
import os
import secrets
import ssl
import subprocess
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPSHandler, Request, build_opener

from cryptography.fernet import Fernet

CLIENT = "autosoc-a2-provision"
BASE = "https://localhost:58443"


def configure(runtime, rbac=False):
    compose = ["docker", "compose", "-f", str(runtime / "compose.json")]
    image = json.loads((runtime / "compose.json").read_text())["services"]["keycloak"]["image"]
    for name, value in (("bff-secret", secrets.token_urlsafe(32)),
                        ("session-key", Fernet.generate_key().decode())):
        path = runtime / name
        if not path.exists():
            path.write_text(value)
            if os.name == "posix":
                path.chmod(0o600)
    credentials_path = runtime / "secrets.json"
    credentials = json.loads(credentials_path.read_text())
    if "backup_password" not in credentials:
        credentials.update(backup_username="f01-recovery-lab-user", backup_password=secrets.token_urlsafe(32))
        credentials_path.write_text(json.dumps(credentials))
    if rbac and "a3_password" not in credentials:
        credentials.update(a3_username="f01-a3-orgb", a3_password=secrets.token_urlsafe(32))
        credentials_path.write_text(json.dumps(credentials))
    env = dict(os.environ, AUTOSOC_TEMP_ADMIN_SECRET=secrets.token_urlsafe(32))
    subprocess.run(compose + ["stop", "keycloak"], check=True, stdout=subprocess.DEVNULL)
    try:
        result = subprocess.run([
            "docker", "run", "--rm", "--network", "none", "--memory", "2g",
            "-e", "AUTOSOC_TEMP_ADMIN_SECRET", "-e", "JAVA_OPTS_KC_HEAP=-Xms256m -Xmx1024m",
            "-v", "autosoc-f01-oidc_keycloak_data:/opt/keycloak/data", image,
            "bootstrap-admin", "service", "--client-id", CLIENT,
            "--client-secret:env", "AUTOSOC_TEMP_ADMIN_SECRET", "--no-prompt", "--db=dev-file"],
            env=env, capture_output=True)
        if result.returncode:
            raise RuntimeError("official offline admin bootstrap failed; inspect locally without publishing credentials")
    finally:
        subprocess.run(compose + ["start", "keycloak"], check=True, stdout=subprocess.DEVNULL)
    opener = build_opener(HTTPSHandler(context=ssl.create_default_context(cafile=str(runtime / "ca.pem"))))
    for _ in range(90):
        try:
            with opener.open(BASE + "/realms/master/.well-known/openid-configuration", timeout=5):
                break
        except (OSError, URLError):
            time.sleep(1)
    else:
        raise RuntimeError("Keycloak did not recover")
    data = urlencode({"grant_type": "client_credentials", "client_id": CLIENT,
                      "client_secret": env["AUTOSOC_TEMP_ADMIN_SECRET"]}).encode()
    with opener.open(Request(BASE + "/realms/master/protocol/openid-connect/token", data=data), timeout=10) as response:
        token = json.load(response)["access_token"]

    def admin(method, path, body=None):
        req = Request(BASE + "/admin/realms/" + path, method=method,
                      data=json.dumps(body).encode() if body is not None else None,
                      headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"})
        with opener.open(req, timeout=10) as response:
            raw = response.read()
            return json.loads(raw) if raw else None
    temporary = admin("GET", "master/clients?clientId=" + CLIENT)
    try:
        payload = {
            "clientId": "autosoc-bff", "enabled": True, "protocol": "openid-connect",
            "publicClient": False, "secret": (runtime / "bff-secret").read_text().strip(),
            "standardFlowEnabled": True, "directAccessGrantsEnabled": False,
            "serviceAccountsEnabled": False,
            "redirectUris": ["https://localhost:58001/api/v1/auth/callback"],
            "webOrigins": [], "attributes": {"pkce.code.challenge.method": "S256"},
            "protocolMappers": [{
                "name": "api-audience", "protocol": "openid-connect",
                "protocolMapper": "oidc-audience-mapper",
                "config": {"included.custom.audience": "autosoc-api",
                           "id.token.claim": "false", "access.token.claim": "true"}}],
        }
        existing = admin("GET", "autosoc-lab/clients?clientId=autosoc-bff")
        if existing:
            admin("PUT", "autosoc-lab/clients/" + existing[0]["id"], payload)
        else:
            admin("POST", "autosoc-lab/clients", payload)
        assert len(admin("GET", "autosoc-lab/clients?clientId=autosoc-bff")) == 1
        users = admin("GET", "autosoc-lab/users?exact=true&username=" + credentials["backup_username"])
        if not users:
            admin("POST", "autosoc-lab/users", {
                "username": credentials["backup_username"], "enabled": True,
                "firstName": "F01", "lastName": "Recovery laboratory",
                "email": "f01-recovery@example.invalid", "emailVerified": True,
                "credentials": [{"type": "password", "value": credentials["backup_password"], "temporary": False}],
            })
        if rbac:
            extra = admin("GET", "autosoc-lab/users?exact=true&username=" + credentials["a3_username"])
            if not extra:
                admin("POST", "autosoc-lab/users", {
                    "username": credentials["a3_username"], "enabled": True,
                    "firstName": "Synthetic A3", "lastName": "Organization B",
                    "email": "a3-orgb@example.invalid", "emailVerified": True,
                    "credentials": [{"type": "password", "value": credentials["a3_password"], "temporary": False}],
                })
    finally:
        for client in temporary:
            admin("DELETE", "master/clients/" + client["id"])
    # The deleted client cannot obtain another token. Existing admin token expires normally.
    req = Request(BASE + "/realms/master/protocol/openid-connect/token", data=data)
    try:
        opener.open(req, timeout=10)
        raise RuntimeError("temporary administrative client still active")
    except HTTPError as error:
        assert error.code in (400, 401)
    print(json.dumps({"bff_client": "configured", "temporary_admin": "deleted",
                      "realm": "preserved", "tls": "verified"}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runtime", type=Path)
    parser.add_argument("--rbac", action="store_true")
    args = parser.parse_args()
    configure(args.runtime, args.rbac)
