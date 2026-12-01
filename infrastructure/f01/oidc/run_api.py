"""Run the API for HTTPS lab verification. Secrets are read only from local files."""
import argparse
import os
import json
from pathlib import Path

import uvicorn


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runtime", type=Path)
    parser.add_argument("--bff", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[3]
    password = (root / "infrastructure/f01/.runtime/lab.env").read_text().strip().split("=",1)[1]
    configured_database = os.environ.get("AUTOSOC_DATABASE_URL")
    os.environ.update({
        "AUTOSOC_DATABASE_URL": "postgresql+psycopg://autosoc_f01:"+password+"@127.0.0.1:55433/autosoc_f01",
        "AUTOSOC_OIDC_ISSUER": "https://localhost:58443/realms/autosoc-lab",
        "AUTOSOC_OIDC_AUDIENCE":"autosoc-api",
        "AUTOSOC_OIDC_HUMAN_CLIENTS":'["autosoc-human"]',
        "AUTOSOC_OIDC_SERVICE_CLIENTS":'["autosoc-service","autosoc-wrong"]',
        "AUTOSOC_OIDC_CA_FILE":str(args.runtime/"ca.pem"),
    })
    if configured_database:
        os.environ["AUTOSOC_DATABASE_URL"] = configured_database
    if args.bff:
        os.environ.update({
            "AUTOSOC_OIDC_HUMAN_CLIENTS": '["autosoc-human","autosoc-bff"]',
            "AUTOSOC_BFF_CLIENT_ID": "autosoc-bff",
            "AUTOSOC_BFF_CLIENT_SECRET_FILE": str(args.runtime/"bff-secret"),
            "AUTOSOC_SESSION_KEY_FILE": str(args.runtime/"session-key"),
            "AUTOSOC_BFF_REDIRECT_URI": "https://localhost:58001/api/v1/auth/callback",
        })
    uvicorn.run("autosoc.main:create_app", factory=True, host="127.0.0.1", port=58001,
                ssl_certfile=str(args.runtime/"server.pem"),ssl_keyfile=str(args.runtime/"server-key.pem"),
                access_log=False,log_level="warning")
