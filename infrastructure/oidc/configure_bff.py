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
import sys
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, quote
from urllib.request import HTTPSHandler, Request, build_opener

from cryptography.fernet import Fernet

CLIENT = "autosoc-a2-provision"
BASE = os.environ.get("AUTOSOC_OIDC_SERVER", "https://localhost:58443")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "infrastructure"))
from autosoc_infra.paths import f01_private_dir  # noqa: E402


def configure(runtime, rbac=False, security=False):
    compose_definition = json.loads((runtime / "compose.json").read_text())
    project_name = compose_definition.get("name", "autosoc-f01-oidc")
    compose = ["docker", "compose", "-p", project_name, "-f", str(runtime / "compose.json")]
    image = compose_definition["services"]["keycloak"]["image"]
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
    if security:
        # H2 must be copied while this single node is stopped.
        backup = (f01_private_dir(ROOT) / "a5-20261204/keycloak-before"
                  if project_name == "autosoc-f01-oidc" else runtime / "keycloak-before")
        if not backup.exists():
            backup.mkdir(mode=0o700, parents=True)
            subprocess.run(["docker", "cp", project_name + "-keycloak-1:/opt/keycloak/data/h2",
                            str(backup / "h2")], check=True, stdout=subprocess.DEVNULL)
            for item in backup.rglob("*"):
                item.chmod(0o700 if item.is_dir() else 0o600)
    try:
        result = subprocess.run([
            "docker", "run", "--rm", "--network", "none", "--memory", "2g",
            "-e", "AUTOSOC_TEMP_ADMIN_SECRET", "-e", "JAVA_OPTS_KC_HEAP=-Xms256m -Xmx1024m",
            "-v", project_name + "_keycloak_data:/opt/keycloak/data", image,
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
        req = Request(BASE + "/admin/realms/" + quote(path, safe="/?=&%"), method=method,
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
            "redirectUris": [os.environ.get("AUTOSOC_BFF_REDIRECT_URI", "https://localhost:58001/api/v1/auth/callback")],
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
        if security:
            security_backup = (f01_private_dir(ROOT) / "a5-20261204/keycloak-before"
                               if project_name == "autosoc-f01-oidc" else runtime / "keycloak-before")
            prior = security_backup / "realm-before.json"
            if not prior.exists():
                prior.write_text(json.dumps(admin("GET", "autosoc-lab")))
                prior.chmod(0o600)
            # Build a small supported flow instead of changing conditional
            # organization/credential branches in Keycloak's evolving default.
            alias = "autosoc-mfa-required-v1"
            form_alias = alias + " forms"
            flows = admin("GET", "autosoc-lab/authentication/flows")
            if not any(flow["alias"] == alias for flow in flows):
                admin("POST", "autosoc-lab/authentication/flows",
                      {"alias": alias, "description": "AutoSOC human password plus required OTP",
                       "providerId": "basic-flow", "topLevel": True, "builtIn": False})
                admin("POST", "autosoc-lab/authentication/flows/" + alias + "/executions/execution",
                      {"provider": "auth-cookie"})
                admin("POST", "autosoc-lab/authentication/flows/" + alias + "/executions/flow",
                      {"alias": form_alias, "type": "basic-flow", "provider": "basic-flow"})
            children = admin("GET", "autosoc-lab/authentication/flows/" + form_alias + "/executions")
            for provider in ("auth-username-password-form", "auth-otp-form"):
                if not any(item.get("providerId") == provider for item in children):
                    admin("POST", "autosoc-lab/authentication/flows/" + form_alias + "/executions/execution",
                          {"provider": provider})
            executions = admin("GET", "autosoc-lab/authentication/flows/" + alias + "/executions")
            for execution in executions:
                requirement = ("REQUIRED" if execution.get("providerId") in
                               ("auth-username-password-form", "auth-otp-form") else "ALTERNATIVE")
                admin("PUT", "autosoc-lab/authentication/flows/" + alias + "/executions",
                      {"id": execution["id"], "requirement": requirement})
            assert len(executions) == 4
            policy = {"browserFlow": alias, "bruteForceProtected": True, "failureFactor": 5,
                      "waitIncrementSeconds": 60, "maxFailureWaitSeconds": 300,
                      "minimumQuickLoginWaitSeconds": 5, "quickLoginCheckMilliSeconds": 1000,
                      "maxDeltaTimeSeconds": 600, "permanentLockout": False,
                      "otpPolicyType": "totp", "otpPolicyAlgorithm": "HmacSHA256",
                      "otpPolicyDigits": 6, "otpPolicyLookAheadWindow": 1,
                      "otpPolicyPeriod": 30, "otpPolicyCodeReusable": False}
            admin("PUT", "autosoc-lab", policy)
            for client_name in ("autosoc-human", "autosoc-bff"):
                client = admin("GET", "autosoc-lab/clients?clientId=" + client_name)[0]
                assert not client.get("directAccessGrantsEnabled") and not client.get("serviceAccountsEnabled")
                assert not client.get("authenticationFlowBindingOverrides"), "Human flow override needs review"
            for username in (credentials["username"], credentials["backup_username"], credentials["a3_username"]):
                user = admin("GET", "autosoc-lab/users?exact=true&username=" + username)[0]
                configured = admin("GET", "autosoc-lab/users/" + user["id"] + "/credentials")
                if not any(item["type"] == "otp" for item in configured):
                    actions = sorted(set(user.get("requiredActions", [])) | {"CONFIGURE_TOTP"})
                    admin("PUT", "autosoc-lab/users/" + user["id"], {"requiredActions": actions})
            # Dedicated synthetic account for lockout tests; never the primary/recovery identities.
            if "mfa_test_username" not in credentials:
                credentials.update(mfa_test_username="autosoc-a5-negative", mfa_test_password=secrets.token_urlsafe(32))
                credentials_path.write_text(json.dumps(credentials))
                credentials_path.chmod(0o600)
            if not admin("GET", "autosoc-lab/users?exact=true&username=" + credentials["mfa_test_username"]):
                admin("POST", "autosoc-lab/users", {
                    "username": credentials["mfa_test_username"], "enabled": True,
                    "firstName": "Synthetic", "lastName": "Security test",
                    "email": "a5@example.invalid", "emailVerified": True,
                    "requiredActions": ["CONFIGURE_TOTP"],
                    "credentials": [{"type": "password", "value": credentials["mfa_test_password"], "temporary": False}]})
            admin("POST", "autosoc-lab/logout-all")
            actual = admin("GET", "autosoc-lab")
            evidence = {key: actual.get(key) for key in policy}
            evidence["human_client_overrides"] = False
            evidence["old_sso_sessions_revoked"] = True
            evidence["executions"] = [{key: item.get(key) for key in ("displayName", "providerId", "requirement", "level")}
                for item in admin("GET", "autosoc-lab/authentication/flows/" + alias + "/executions")]
            target = (ROOT / "docs/phases/F01/evidence/F01-A5_IDP_POLICY.json"
                      if project_name == "autosoc-f01-oidc" else runtime / "idp-security-policy.json")
            target.write_text(json.dumps(evidence, indent=2) + chr(10))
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
    parser.add_argument("--security", action="store_true")
    args = parser.parse_args()
    configure(args.runtime, args.rbac or args.security, args.security)
