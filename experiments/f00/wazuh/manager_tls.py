"""Seed the manager API configuration in the lab's writable volume."""
import argparse
from pathlib import Path

import yaml

CERTS = "config/wazuh_indexer_ssl_certs"
API_CONFIG = "config/manager-api.yaml"


def configure(service, runtime):
    (runtime / API_CONFIG).write_text("intervals:\n  request_timeout: 35\n", encoding="utf-8")
    service["volumes"] = [mount for mount in service["volumes"]
                          if ":/var/ossec/api/configuration/ssl/" not in mount and ":/opt/f00-tls/" not in mount]
    service["volumes"] += [
        f"./{CERTS}/wazuh.manager.pem:/opt/f00-tls/server.crt:ro",
        f"./{CERTS}/wazuh.manager-key.pem:/opt/f00-tls/server.key:ro",
        f"./{API_CONFIG}:/opt/f00-tls/api.yaml:ro",
    ]
    service["entrypoint"] = ["/bin/sh", "-ec",
        "install -d -m 770 -o root -g wazuh /var/ossec/api/configuration/ssl; "
        "install -m 640 -o root -g wazuh /opt/f00-tls/server.key /var/ossec/api/configuration/ssl/server.key; "
        "install -m 644 -o root -g wazuh /opt/f00-tls/server.crt /var/ossec/api/configuration/ssl/server.crt; "
        "install -m 640 -o root -g wazuh /opt/f00-tls/api.yaml /var/ossec/api/configuration/api.yaml; exec /init"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runtime", type=Path)
    args = parser.parse_args()
    path = args.runtime / "compose.yaml"
    config = yaml.safe_load(path.read_text(encoding="utf-8"))
    configure(config["services"]["wazuh.manager"], args.runtime)
    path.write_text(yaml.safe_dump(config, sort_keys=False), encoding="utf-8", newline="\n")
