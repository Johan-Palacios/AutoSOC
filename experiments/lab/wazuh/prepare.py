"""Prepare an isolated Wazuh 4.14.11 single-node lab from its upstream revision."""
import argparse
import ipaddress
import os
import re
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.request import urlopen

from manager_tls import configure as configure_manager_tls

import bcrypt
import yaml
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

UPSTREAM = "https://raw.githubusercontent.com/wazuh/wazuh-docker/5eb6bcd01bd1b231f391d20634a3e34b443090e2/single-node/"
CLUSTER = "config/wazuh_cluster/wazuh_manager.conf"
INDEXER = "config/wazuh_indexer/wazuh.indexer.yml"
USERS = "config/wazuh_indexer/internal_users.yml"
CERTS = "config/wazuh_indexer_ssl_certs"
DASHBOARD = "config/wazuh_dashboard/opensearch_dashboards.yml"
WAZUH_APP = "config/wazuh_dashboard/wazuh.yml"
MARKER = "AutoSOC F00 benign validation marker"
RULES = """<group name="f00_lab,">
  <rule id="100101" level="8">
    <program_name>^autosoc-f00$</program_name>
    <match>AutoSOC F00 benign validation marker</match>
    <description>AutoSOC F00 controlled validation event</description>
  </rule>
</group>
"""


def upstream(path):
    with urlopen(UPSTREAM + path, timeout=15) as response:
        return response.read().decode("utf-8")


def put(root, name, content):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")


def subject(common_name):
    values = [(NameOID.COUNTRY_NAME, "US"), (NameOID.LOCALITY_NAME, "California"),
              (NameOID.ORGANIZATION_NAME, "Wazuh"), (NameOID.ORGANIZATIONAL_UNIT_NAME, "Wazuh"),
              (NameOID.COMMON_NAME, common_name)]
    return x509.Name([x509.NameAttribute(oid, value) for oid, value in values])


def issue(root, name, ca_key, issuer, *, is_ca=False):
    key = ca_key if is_ca else rsa.generate_private_key(public_exponent=65537, key_size=2048)
    now = datetime.now(timezone.utc)
    builder = (x509.CertificateBuilder().subject_name(subject(name)).issuer_name(issuer)
               .public_key(key.public_key()).serial_number(x509.random_serial_number())
               .not_valid_before(now - timedelta(minutes=5)).not_valid_after(now + timedelta(days=30))
               .add_extension(x509.BasicConstraints(ca=is_ca, path_length=0 if is_ca else None), critical=True)
               .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), critical=False)
               .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()), critical=False)
               .add_extension(x509.KeyUsage(digital_signature=not is_ca, content_commitment=False,
                                            key_encipherment=not is_ca, data_encipherment=False,
                                            key_agreement=False, key_cert_sign=is_ca, crl_sign=is_ca,
                                            encipher_only=False, decipher_only=False), critical=True))
    if not is_ca:
        builder = builder.add_extension(x509.ExtendedKeyUsage([
            ExtendedKeyUsageOID.SERVER_AUTH, ExtendedKeyUsageOID.CLIENT_AUTH
        ]), critical=False)
        builder = builder.add_extension(x509.SubjectAlternativeName([
            x509.DNSName(name), x509.DNSName("localhost"), x509.IPAddress(ipaddress.ip_address("127.0.0.1"))
        ]), critical=False)
        key_path = root / CERTS / (name + "-key.pem")
        key_path.parent.mkdir(parents=True, exist_ok=True)
        key_path.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                               serialization.NoEncryption()))
    certificate = builder.sign(ca_key, hashes.SHA256()).public_bytes(serialization.Encoding.PEM).decode()
    put(root, CERTS + "/" + name + ".pem", certificate)
    return certificate


def locked_images(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))["wazuh"] if path.exists() else {}


def make_certificates(root):
    ca_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    ca = issue(root, "root-ca", ca_key, subject("root-ca"), is_ca=True)
    put(root, CERTS + "/root-ca-manager.pem", ca)
    for name in ("admin", "wazuh.indexer", "wazuh.manager", "wazuh.dashboard"):
        issue(root, name, ca_key, subject("root-ca"))

def prepare(root):
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    if (root / "compose.yaml").exists():
        raise ValueError("This runtime already exists. Reuse its configuration or supply a fresh directory.")
    secrets_map = {key: secrets.token_hex(20) + "Az!7" for key in ("INDEX", "DASH", "API", "API_ROOT", "READER", "INDEX_READER")}
    files = {name: upstream(name) for name in ("docker-compose.yml", CLUSTER, INDEXER, USERS, DASHBOARD, WAZUH_APP)}
    make_certificates(root)

    config = yaml.safe_load(files["docker-compose.yml"])
    services = config["services"]
    lock = locked_images(Path(__file__).resolve().parents[1] / "images.lock.yaml")
    for name, service in services.items():
        service["image"] = lock.get(name, service["image"])
        service["restart"] = "no"
        service["logging"] = {"driver": "json-file", "options": {"max-size": "10m", "max-file": "2"}}
    manager, indexer, dashboard = (services["wazuh." + name] for name in ("manager", "indexer", "dashboard"))
    manager["ports"] = ["127.0.0.1:55500:55000"]
    indexer["ports"] = ["127.0.0.1:59200:9200"]
    dashboard["ports"] = ["127.0.0.1:55601:5601"]
    manager["mem_limit"], indexer["mem_limit"], dashboard["mem_limit"] = "3g", "4g", "2g"
    manager["environment"] = {
        "INDEXER_URL": "https://wazuh.indexer:9200", "INDEXER_USERNAME": "admin",
        "INDEXER_PASSWORD": secrets_map["INDEX"], "FILEBEAT_SSL_VERIFICATION_MODE": "full",
        "SSL_CERTIFICATE_AUTHORITIES": "/etc/ssl/root-ca.pem", "SSL_CERTIFICATE": "/etc/ssl/filebeat.pem",
        "SSL_KEY": "/etc/ssl/filebeat.key", "API_USERNAME": "wazuh-wui", "API_PASSWORD": secrets_map["API"],
    }
    indexer["environment"] = {"OPENSEARCH_JAVA_OPTS": "-Xms1g -Xmx1g"}
    dashboard["environment"] = {
        "INDEXER_USERNAME": "admin", "INDEXER_PASSWORD": secrets_map["INDEX"],
        "WAZUH_API_URL": "https://wazuh.manager", "DASHBOARD_USERNAME": "kibanaserver",
        "DASHBOARD_PASSWORD": secrets_map["DASH"], "API_USERNAME": "wazuh-wui", "API_PASSWORD": secrets_map["API"],
        "NODE_EXTRA_CA_CERTS": "/usr/share/wazuh-dashboard/certs/root-ca.pem",
    }
    manager["volumes"] += [
        f"./{CERTS}/wazuh.manager.pem:/var/ossec/api/configuration/ssl/server.crt:ro",
        f"./{CERTS}/wazuh.manager-key.pem:/var/ossec/api/configuration/ssl/server.key:ro",
        "./config/local_rules.xml:/var/ossec/etc/rules/f00_rules.xml:ro",
        "./config/validation.log:/var/log/f00-validation.log:ro",
    ]
    configure_manager_tls(manager, root)
    for service, url, ca_path in (
        (manager, "https://wazuh.manager:55000/", "/etc/ssl/root-ca.pem"),
        (indexer, "https://wazuh.indexer:9200/", "/usr/share/wazuh-indexer/config/certs/root-ca.pem"),
        (dashboard, "https://wazuh.dashboard:5601/api/status", "/usr/share/wazuh-dashboard/certs/root-ca.pem"),
    ):
        service["healthcheck"] = {"test": ["CMD-SHELL", f"curl -sS --max-time 4 --cacert {ca_path} "
                                          f"-o /dev/null -w '%{{http_code}}' {url} | grep -Eq '^(200|302|401)$'"],
                                  "interval": "10s", "timeout": "5s", "retries": 30, "start_period": "20s"}

    users = yaml.safe_load(files[USERS])
    for name, key in (("admin", "INDEX"), ("kibanaserver", "DASH")):
        users[name]["hash"] = bcrypt.hashpw(secrets_map[key].encode(), bcrypt.gensalt()).decode()
    users = {name: users[name] for name in ("_meta", "admin", "kibanaserver")}
    users["f00_reader"] = {"hash": bcrypt.hashpw(secrets_map["INDEX_READER"].encode(), bcrypt.gensalt()).decode(),
                           "reserved": False, "backend_roles": [], "description": "F00 Indexer alert reader"}
    put(root, USERS, yaml.safe_dump(users, sort_keys=False))

    index_settings = yaml.safe_load(files[INDEXER])
    index_settings.update({"plugins.security.ssl.transport.enforce_hostname_verification": True,
                           "cluster.routing.allocation.disk.threshold_enabled": True})
    put(root, INDEXER, yaml.safe_dump(index_settings, sort_keys=False))
    dashboard_settings = yaml.safe_load(files[DASHBOARD])
    dashboard_settings["opensearch.ssl.verificationMode"] = "full"
    dashboard_settings["opensearch.username"] = "kibanaserver"
    dashboard_settings["opensearch.password"] = secrets_map["DASH"]
    put(root, DASHBOARD, yaml.safe_dump(dashboard_settings, sort_keys=False))
    app_settings = yaml.safe_load(files[WAZUH_APP])
    next(iter(app_settings["hosts"][0].values()))["password"] = secrets_map["API"]
    put(root, WAZUH_APP, yaml.safe_dump(app_settings, sort_keys=False))

    manager_settings = files[CLUSTER]
    manager_settings = re.sub(r"(<active-response>).*?(</active-response>)", r"\1<disabled>yes</disabled>\2",
                              manager_settings, flags=re.DOTALL)
    manager_settings = manager_settings.replace("</ossec_config>", """
  <localfile>
    <location>/var/log/f00-validation.log</location>
    <log_format>syslog</log_format>
  </localfile>
</ossec_config>""", 1)
    put(root, CLUSTER, manager_settings)
    put(root, "config/local_rules.xml", RULES)
    put(root, "config/validation.log", "")
    put(root, "secrets.env", "".join(f"{name}={value}\n" for name, value in secrets_map.items()))
    put(root, "compose.yaml", yaml.safe_dump(config, sort_keys=False))
    if os.name == "posix":
        for path in root.rglob("*"):
            if path.is_file() and path.name in {"secrets.env", "compose.yaml", "wazuh.yml", "opensearch_dashboards.yml"}:
                path.chmod(0o600)
    print("Prepared single-node lab configuration at " + str(root))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runtime", type=Path)
    operation = parser.add_mutually_exclusive_group()
    operation.add_argument("--emit-event", action="store_true")
    operation.add_argument("--refresh-certs", action="store_true")
    args = parser.parse_args()
    if args.refresh_certs:
        if not (args.runtime / "compose.yaml").is_file():
            parser.error("the named Wazuh lab runtime does not exist")
        make_certificates(args.runtime)
    elif args.emit_event:
        now = datetime.now().strftime("%b %d %H:%M:%S")
        with (args.runtime / "config" / "validation.log").open("a", encoding="utf-8", newline="\n") as log:
            log.write(f"{now} wazuh-f00 autosoc-f00: {MARKER}\n")
    else:
        prepare(args.runtime.resolve())


if __name__ == "__main__":
    main()
