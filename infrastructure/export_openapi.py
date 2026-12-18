"""Export the actual configured FastAPI OpenAPI document for F01-C consumers."""
import argparse
import json
from pathlib import Path

from autosoc.config import Settings
from autosoc.main import create_app
from autosoc_infra.paths import f01_private_dir

ROOT = Path(__file__).resolve().parents[1]


def export(runtime: Path, destination: Path) -> None:
    settings = Settings(
        environment="development",
        database_url_file=str(f01_private_dir(ROOT) / "api.url"),
        oidc_issuer="https://localhost:58443/realms/autosoc-lab",
        oidc_audience="autosoc-api",
        oidc_human_clients=frozenset({"autosoc-human", "autosoc-bff"}),
        oidc_service_clients=frozenset({"autosoc-service", "autosoc-wrong"}),
        oidc_ca_file=str(runtime / "ca.pem"),
        bff_client_id="autosoc-bff",
        bff_client_secret_file=str(runtime / "bff-secret"),
        session_key_file=str(runtime / "session-key"),
        bff_redirect_uri="https://localhost:58001/api/v1/auth/callback",
    )
    app = create_app(settings)
    schema = app.openapi()
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(schema, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    app.state.engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runtime", type=Path)
    parser.add_argument("--output", type=Path,
                        default=ROOT / "docs/phases/F01/evidence/F01-B_OPENAPI.json")
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    export(args.runtime, output)
    print(json.dumps({"openapi": "exported", "path": str(output.relative_to(ROOT))}))
