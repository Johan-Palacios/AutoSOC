"""Run the API for HTTPS lab verification. Secrets are read only from local files."""
import argparse
import os
import sys
from pathlib import Path

import uvicorn


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runtime", type=Path)
    parser.add_argument("--bff", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root / "infrastructure"))
    from autosoc_infra.paths import f01_private_dir

    private = f01_private_dir(root)
    from autosoc.database import load_url
    for key in list(os.environ):
        if ("DATABASE_URL" in key and key not in ("AUTOSOC_DATABASE_URL", "AUTOSOC_DATABASE_URL_FILE")) or key == "PGPASSWORD":
            del os.environ[key]
    if not os.environ.get("AUTOSOC_DATABASE_URL") and not os.environ.get("AUTOSOC_DATABASE_URL_FILE"):
        os.environ["AUTOSOC_DATABASE_URL_FILE"] = str(private/"api.url")
    load_url("api")
    os.environ.update({
        "AUTOSOC_OIDC_ISSUER": os.environ.get("AUTOSOC_OIDC_ISSUER", "https://localhost:58443/realms/autosoc-lab"),
        "AUTOSOC_OIDC_AUDIENCE": "autosoc-api",
        "AUTOSOC_OIDC_HUMAN_CLIENTS": '["autosoc-human"]',
        "AUTOSOC_OIDC_SERVICE_CLIENTS": '["autosoc-service","autosoc-wrong"]',
        "AUTOSOC_OIDC_CA_FILE": str(args.runtime/"ca.pem"),
    })
    if args.bff:
        os.environ.update({
            "AUTOSOC_OIDC_HUMAN_CLIENTS": '["autosoc-human","autosoc-bff"]',
            "AUTOSOC_BFF_CLIENT_ID": "autosoc-bff",
            "AUTOSOC_BFF_CLIENT_SECRET_FILE": str(args.runtime/"bff-secret"),
            "AUTOSOC_SESSION_KEY_FILE": str(args.runtime/"session-key"),
            "AUTOSOC_BFF_REDIRECT_URI": os.environ.get("AUTOSOC_BFF_REDIRECT_URI", "https://localhost:58001/api/v1/auth/callback"),
        })
    uvicorn.run("autosoc.main:create_app", factory=True,
                host=os.environ.get("AUTOSOC_E2E_API_HOST", "127.0.0.1"),
                port=int(os.environ.get("AUTOSOC_E2E_API_PORT", "58001")),
                ssl_certfile=str(args.runtime/"server.pem"),ssl_keyfile=str(args.runtime/"server-key.pem"),
                access_log=False,log_level="warning")
