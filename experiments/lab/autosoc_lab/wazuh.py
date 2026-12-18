"""Read-only Wazuh Server and Indexer clients for an authorized lab."""
from __future__ import annotations

import base64
import hashlib
import json
from datetime import datetime, timezone
from urllib.parse import quote
from uuid import NAMESPACE_URL, uuid5

from .http import RemoteError, endpoint, exchange


def basic(user, password):
    return "Basic " + base64.b64encode(f"{user}:{password}".encode()).decode("ascii")


def utc(value):
    stamp = datetime.fromisoformat(value)
    if stamp.tzinfo is None:
        raise ValueError("Wazuh timestamp must include a UTC offset")
    return stamp.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


class Wazuh:
    def __init__(self, manager, manager_user, manager_password, manager_ca,
                 indexer, indexer_user, indexer_password, indexer_ca):
        self.manager = endpoint(manager)
        self.manager_basic = basic(manager_user, manager_password)
        self.manager_ca = manager_ca
        self.indexer = endpoint(indexer)
        self.indexer_basic = basic(indexer_user, indexer_password)
        self.indexer_ca = indexer_ca

    def inventory(self):
        token = exchange(
            self.manager + "/security/user/authenticate",
            payload={}, headers={"Authorization": self.manager_basic}, ca_file=self.manager_ca,
        )["data"]["token"]
        results = {}
        for name, path in {
            "health": "/manager/status", "agents": "/agents?limit=100", "groups": "/groups?limit=100"
        }.items():
            results[name] = exchange(
                self.manager + path, headers={"Authorization": "Bearer " + token}, ca_file=self.manager_ca
            )["data"]
        return results

    def alerts(self, since, until, *, limit=1000):
        if not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000")
        start, end = utc(since), utc(until)
        start_dt, end_dt = datetime.fromisoformat(start), datetime.fromisoformat(end)
        if not 0 < (end_dt - start_dt).total_seconds() <= 86400:
            raise ValueError("select a positive range of at most 24 hours")
        query = {"query": {"range": {"timestamp": {"gte": start, "lt": end}}},
                 "sort": [{"timestamp": "asc"}, {"id": {"order": "asc", "unmapped_type": "keyword"}}, {"_index": "asc"}],
                 "_source": ["id", "timestamp", "rule.id", "rule.level", "agent.id"]}
        seen = 0
        while seen < limit:
            query["size"] = min(100, limit - seen)
            result = exchange(self.indexer + "/wazuh-alerts*/_search", payload=query,
                              headers={"Authorization": self.indexer_basic}, ca_file=self.indexer_ca)
            if result.get("timed_out") or result.get("_shards", {}).get("failed", 0):
                raise RemoteError("incomplete_indexer_search", True)
            hits = result["hits"]["hits"]
            for hit in hits:
                yield hit
            seen += len(hits)
            if len(hits) < query["size"]:
                return
            query["search_after"] = hits[-1]["sort"]


def normalize(hit, organization_id, connector="wazuh-f00", *, now=None):
    source = hit["_source"]
    index = hit["_index"]
    document_id = hit["_id"]
    rule_id = str(source["rule"]["id"])
    agent_id = str(source["agent"]["id"])
    level = int(source["rule"]["level"])
    if not 0 <= level <= 16:
        raise ValueError("Wazuh rule level outside expected range")
    external_id = f"{index}/{document_id}"
    connector_id = str(uuid5(NAMESPACE_URL, connector))
    key = f"{organization_id}/{connector_id}/{external_id}"
    event_id = str(uuid5(NAMESPACE_URL, key))
    evidence_id = str(uuid5(NAMESPACE_URL, key + "/evidence"))
    digest = hashlib.sha256(json.dumps(source, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    severity = next(label for floor, label in [
        (13, "CRITICAL"), (10, "HIGH"), (7, "MEDIUM"), (3, "LOW"), (0, "INFO")
    ] if level >= floor)
    event = {
        "event_id": event_id,
        "type": "alert.created",
        "schema_version": "1.0",
        "occurred_at": utc(source["timestamp"]),
        "received_at": (now or datetime.now(timezone.utc)).isoformat(),
        "organization_id": organization_id,
        "source": {"id": connector_id, "kind": "connector", "external_id": external_id},
        "correlation_id": event_id,
        "priority": {"CRITICAL": "P0", "HIGH": "P1", "MEDIUM": "P2"}.get(severity, "P3"),
        "payload": {
            "alert_id": event_id, "source_rule_id": rule_id, "source_level": level,
            "normalized_severity": severity, "title": f"Wazuh rule {rule_id}", "references": [evidence_id],
        },
        "evidence_refs": [evidence_id],
    }
    evidence = {"id": evidence_id, "kind": "indexer",
                "locator": f"/{quote(index, safe='')}/_doc/{quote(document_id, safe='')}", "sha256": digest}
    return event, evidence, agent_id
