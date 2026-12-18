"""Prepare an isolated HTTPS Keycloak realm and a local API test configuration."""
import argparse
import ipaddress
import json
import os
import re
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID

ISSUER = "https://localhost:{port}/realms/autosoc-lab"


def write(path, body):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")
    if os.name == "posix":
        path.chmod(0o600)


def prepare(runtime, image, project_name="autosoc-f01-oidc", keycloak_port=58443,
            callback_uri="http://127.0.0.1:58002/callback"):
    if not re.fullmatch(r"[a-z][a-z0-9_-]{0,62}", project_name):
        raise ValueError("project name must be a lowercase Docker Compose identifier")
    runtime.mkdir(parents=True, exist_ok=True, mode=0o700)
    if (runtime / "secrets.json").exists():
        raise ValueError("reuse the existing runtime instead of replacing its secrets")
    values = {"service_secret": secrets.token_urlsafe(32), "wrong_secret": secrets.token_urlsafe(32),
              "username": "f01-lab-user", "password": secrets.token_urlsafe(32)}
    write(runtime / "secrets.json", json.dumps(values))
    now = datetime.now(timezone.utc)
    ca_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "AutoSOC F01 OIDC lab CA")])
    ca = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(ca_key.public_key())
          .serial_number(x509.random_serial_number()).not_valid_before(now-timedelta(minutes=5))
          .not_valid_after(now+timedelta(days=30)).add_extension(x509.BasicConstraints(ca=True,path_length=0),True)
          .add_extension(x509.SubjectKeyIdentifier.from_public_key(ca_key.public_key()), False)
          .add_extension(x509.KeyUsage(False,False,False,False,False,True,True,False,False),True)
          .sign(ca_key, hashes.SHA256()))
    key = rsa.generate_private_key(public_exponent=65537,key_size=2048)
    cert = (x509.CertificateBuilder().subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,"localhost")]))
            .issuer_name(name).public_key(key.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(now-timedelta(minutes=5)).not_valid_after(now+timedelta(days=30))
            .add_extension(x509.BasicConstraints(ca=False,path_length=None),True)
            .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()),False)
            .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()),False)
            .add_extension(x509.SubjectAlternativeName([x509.DNSName("localhost"),
                          x509.IPAddress(ipaddress.ip_address("127.0.0.1"))]),False)
            .add_extension(x509.KeyUsage(True,False,True,False,False,False,False,False,False),True)
            .sign(ca_key,hashes.SHA256()))
    write(runtime/"ca.pem",ca.public_bytes(serialization.Encoding.PEM).decode())
    write(runtime/"server.pem",cert.public_bytes(serialization.Encoding.PEM).decode())
    write(runtime/"server-key.pem",key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,
                                                      serialization.NoEncryption()).decode())
    def audience(value):
        return [{"name":"api-audience","protocol":"openid-connect","protocolMapper":"oidc-audience-mapper",
                 "config":{"included.custom.audience":value,"id.token.claim":"false","access.token.claim":"true"}}]
    def service(name, secret, aud):
        return {"clientId":name,"enabled":True,"protocol":"openid-connect","publicClient":False,"secret":secret,
                "serviceAccountsEnabled":True,"standardFlowEnabled":False,"directAccessGrantsEnabled":False,
                "protocolMappers":audience(aud)}
    realm = {"realm":"autosoc-lab","enabled":True,"sslRequired":"all","registrationAllowed":False,
             "bruteForceProtected":True,"accessTokenLifespan":120,"defaultSignatureAlgorithm":"RS256",
             "clients":[{"clientId":"autosoc-api","enabled":True,"bearerOnly":True,"protocol":"openid-connect"},
                        service("autosoc-service",values["service_secret"],"autosoc-api"),
                        service("autosoc-wrong",values["wrong_secret"],"different-api"),
                        {"clientId":"autosoc-human","enabled":True,"publicClient":True,"protocol":"openid-connect",
                         "standardFlowEnabled":True,"directAccessGrantsEnabled":False,
                         "redirectUris":[callback_uri],"webOrigins":[],
                         "attributes":{"pkce.code.challenge.method":"S256"},"protocolMappers":audience("autosoc-api")}],
             "users":[{"username":values["username"],"enabled":True,"emailVerified":True,
                       "firstName":"F01","lastName":"Laboratory","email":"f01@example.invalid",
                       "credentials":[{"type":"password","value":values["password"],"temporary":False}]}]}
    write(runtime/"realm.json",json.dumps(realm))
    compose = {"name":project_name,"services":{"keycloak":{
        "image":image,"command":["start-dev","--http-enabled=false","--https-port=8443",f"--hostname=https://localhost:{keycloak_port}",
                                "--https-certificate-file=/lab/server.pem","--https-certificate-key-file=/lab/server-key.pem",
                                "--import-realm"],
        "environment":{"KC_HEALTH_ENABLED":"true","KC_HTTP_MANAGEMENT_SCHEME":"http","JAVA_OPTS_KC_HEAP":"-Xms256m -Xmx1024m"},
        "ports":[f"127.0.0.1:{keycloak_port}:8443"],"mem_limit":"2g",
        "volumes":["keycloak_data:/opt/keycloak/data","./server.pem:/lab/server.pem:ro",
                   "./server-key.pem:/lab/server-key.pem:ro","./realm.json:/opt/keycloak/data/import/realm.json:ro"],
        "healthcheck":{"test":["CMD-SHELL","exec 3<>/dev/tcp/127.0.0.1/9000; printf 'GET /health/ready HTTP/1.0\\r\\n\\r\\n' >&3; cat <&3 | grep -q UP"],
                       "interval":"10s","timeout":"5s","retries":30,"start_period":"30s"}}},
        "volumes":{"keycloak_data":{}}}
    write(runtime/"compose.json",json.dumps(compose))
    print("Lab prepared. Credentials stay in the private runtime.")


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runtime",type=Path)
    parser.add_argument("--image",required=True)
    parser.add_argument("--project-name",default="autosoc-f01-oidc",
                        help="isolated Compose project and volume prefix")
    parser.add_argument("--keycloak-port",type=int,default=58443)
    parser.add_argument("--callback-uri",default="http://127.0.0.1:58002/callback")
    args=parser.parse_args()
    prepare(args.runtime,args.image,args.project_name,args.keycloak_port,args.callback_uri)
