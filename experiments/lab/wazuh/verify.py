"""Configure and verify read-only access to the isolated Wazuh F00 stack."""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from autosoc_lab.cli import EXPERIMENT_ORG, db
from autosoc_lab.http import RemoteError, exchange
from autosoc_lab.wazuh import Wazuh, basic, normalize
from autosoc_lab.worker import step

MANAGER = "https://127.0.0.1:55500"
INDEXER = "https://127.0.0.1:59200"
DASHBOARD = "https://127.0.0.1:55601"
USER = "f00_reader"


def authenticate(user, password, ca):
    response = exchange(MANAGER + "/security/user/authenticate", payload={},
                        headers={"Authorization": basic(user, password)}, ca_file=ca, timeout=45)
    return "Bearer " + response["data"]["token"]


def configure_manager(settings, ca):
    token = authenticate("wazuh-wui", settings["API"], ca)

    def request(path, payload=None, method=None):
        result = exchange(MANAGER + path, headers={"Authorization": token}, ca_file=ca,
                          payload=payload, method=method, timeout=45)
        if result.get("error") or result["data"].get("total_failed_items"):
            codes = [item.get("error", {}).get("code") for item in result.get("data", {}).get("failed_items", [])]
            raise ValueError(f"manager_bootstrap_rejected {path} error={result.get('error')} failures={codes}")
        return result["data"]["affected_items"]

    users = {item["username"]: item for item in request("/security/users?limit=100")}
    try:
        root_token = authenticate("wazuh", settings["API_ROOT"], ca)
    except RemoteError as error:
        if str(error) not in {"http_401", "http_403"}:
            raise
        root_id = users["wazuh"]["id"]
        request(f"/security/users/{root_id}", payload={"password": settings["API_ROOT"]}, method="PUT")
        root_token = authenticate("wazuh", settings["API_ROOT"], ca)
    token = root_token
    roles = {item["name"]: item["id"] for item in request("/security/roles?limit=100")}
    if "f00_telemetry_reader" not in roles:
        role = request("/security/roles", {"name": "f00_telemetry_reader"})[0]["id"]
    else:
        role = roles["f00_telemetry_reader"]
    policies = {item["name"]: item["id"] for item in request("/security/policies?limit=100")}
    wanted = set()
    for name, action, resource in (
        ("f00_manager_read", "manager:read", "*:*:*"),
        ("f00_agent_read", "agent:read", "agent:id:*"),
        ("agents_read_groups", "group:read", "group:id:*"),
    ):
        if name not in policies:
            policy = {"actions": [action], "resources": [resource], "effect": "allow"}
            wanted.add(request("/security/policies", {"name": name, "policy": policy})[0]["id"])
        else:
            wanted.add(policies[name])
    role_record = next(item for item in request("/security/roles?limit=100") if item["id"] == role)
    missing = sorted(wanted - set(role_record["policies"]))
    if missing:
        request(f"/security/roles/{role}/policies?policy_ids=" + ",".join(map(str, missing)), method="POST")
    user = users.get(USER)
    if user is None:
        user = request("/security/users", {"username": USER, "password": settings["READER"]})[0]
    if role not in user["roles"]:
        request(f"/security/users/{user['id']}/roles?role_ids={role}", method="POST")


def configure_indexer(settings, ca):
    headers = {"Authorization": basic("admin", settings["INDEX"])}
    role_settings = {
        "cluster_permissions": ["cluster_composite_ops_ro"],
        "index_permissions": [{"index_patterns": ["wazuh-alerts*"], "allowed_actions": ["read"]}],
        "tenant_permissions": [],
    }
    base = INDEXER + "/_plugins/_security/api/"
    exchange(base + "roles/f00_alert_read", method="PUT", payload=role_settings, headers=headers, ca_file=ca)
    exchange(base + "rolesmapping/f00_alert_read", method="PUT", payload={"users": [USER]},
             headers=headers, ca_file=ca)


def rejected(call, expected):
    try:
        call()
    except RemoteError as error:
        if str(error) == expected:
            return True
        raise
    raise RuntimeError("permission or TLS negative test unexpectedly passed")


def run(args):
    runtime = args.runtime
    settings = dict(line.split("=", 1) for line in (runtime / "secrets.env").read_text().splitlines())
    ca = str(runtime / "config" / "wazuh_indexer_ssl_certs" / "root-ca.pem")
    if args.configure:
        configure_manager(settings, ca)
        configure_indexer(settings, ca)
    client = Wazuh(MANAGER, USER, settings["READER"], ca, INDEXER, USER, settings["INDEX_READER"], ca)
    inventory = client.inventory()
    token = authenticate(USER, settings["READER"], ca)
    evidence = {
        "manager_daemons": inventory["health"]["affected_items"][0],
        "agents_total": inventory["agents"]["total_affected_items"],
        "groups_total": inventory["groups"]["total_affected_items"],
        "manager_admin_read_denied": rejected(lambda: exchange(
            MANAGER + "/security/config", headers={"Authorization": token}, ca_file=ca), "http_403"),
        "indexer_admin_read_denied": rejected(lambda: exchange(
            INDEXER + "/_plugins/_security/api/internalusers",
            headers={"Authorization": basic(USER, settings["INDEX_READER"])}, ca_file=ca), "http_403"),
        "indexer_untrusted_ca_denied": rejected(lambda: exchange(INDEXER + "/"), "tls_verification_failed"),
    }
    admin = {"Authorization": basic("admin", settings["INDEX"])}
    health = exchange(INDEXER + "/_cluster/health", headers=admin, ca_file=ca)
    evidence["indexer_cluster"] = {"status": health["status"], "nodes": health["number_of_nodes"]}
    dashboard_login = exchange(
        DASHBOARD + "/auth/login", payload={"username": "admin", "password": settings["INDEX"]},
        headers={"osd-xsrf": "f00"}, ca_file=ca,
        read=lambda response: {"status": response.status, "session_cookie": bool(response.headers.get("Set-Cookie"))},
    )
    evidence["dashboard_login"] = dashboard_login

    if args.alert:
        end = datetime.now(timezone.utc)
        start = end - timedelta(hours=2)
        hits = [hit for hit in client.alerts(start.isoformat(), end.isoformat())
                if str(hit["_source"]["rule"]["id"]) == "100101"]
        evidence["lab_alerts"] = len(hits)
        if not hits:
            raise RuntimeError("no controlled Wazuh alert has reached the Indexer")
        store = db()
        event, reference, agent = normalize(hits[-1], EXPERIMENT_ORG)
        event_id, inserted = store.ingest(event, reference, agent, synthetic=True)
        evidence["alert"] = {"rule_id": event["payload"]["source_rule_id"], "source_hash": reference["sha256"],
                             "recorded_id": event_id, "inserted": inserted}
        duplicate = store.ingest(*normalize(hits[-1], EXPERIMENT_ORG), synthetic=True)
        evidence["replay_same_id"] = duplicate == (event_id, False)
        if args.case:
            step(store, "create_case", event_id=event_id)
            evidence["case"] = store.summary(event_id)
    return evidence


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runtime", type=Path)
    parser.add_argument("--configure", action="store_true")
    parser.add_argument("--alert", action="store_true")
    parser.add_argument("--case", action="store_true")
    try:
        print(json.dumps(run(parser.parse_args()), indent=2))
    except (RemoteError, RuntimeError, ValueError) as error:
        parser.exit(1, str(error) + "\n")
