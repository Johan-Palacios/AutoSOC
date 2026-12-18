"""Scan pinned container images with local Trivy; write reports and SBOMs."""
from __future__ import annotations

import argparse
import collections
import json
import re
import subprocess
import sys
from pathlib import Path

from autosoc_infra.paths import f01_tool_cache

TRIVY_IMAGE = "aquasec/trivy@sha256:bcc376de8d77cfe086a917230e818dc9f8528e3c852f7b1aff648949b6258d1c"


def run_trivy(scanner: str, image: str, output_format: str, cache: Path) -> bytes:
    command = [
        "docker", "run", "--rm", "--network", "bridge",
        "-v", "/var/run/docker.sock:/var/run/docker.sock",
        "-v", str(cache) + ":/root/.cache/trivy",
        scanner, "--quiet", "image", "--scanners", "vuln",
        "--list-all-pkgs", "--format", output_format, image,
    ]
    completed = subprocess.run(command, check=False, capture_output=True)
    if completed.returncode:
        sys.stderr.buffer.write(completed.stderr)
        raise RuntimeError(f"Trivy failed for {image} ({completed.returncode})")
    return completed.stdout


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app", required=True, help="Pinned application image reference")
    parser.add_argument("--postgres", required=True, help="Pinned PostgreSQL image reference")
    parser.add_argument("--keycloak", required=True, help="Pinned Keycloak image reference")
    parser.add_argument("--output", type=Path, required=True, help="Evidence output directory")
    parser.add_argument("--trivy-image", default=TRIVY_IMAGE, help="Pinned local Trivy image")
    args = parser.parse_args()

    args.output.mkdir(parents=True, exist_ok=True)
    root = Path(__file__).resolve().parents[1]
    cache = f01_tool_cache(root) / "trivy-cache"
    cache.mkdir(parents=True, exist_ok=True)
    scans = {"app": args.app, "postgres": args.postgres, "keycloak": args.keycloak}
    summary: dict[str, object] = {"scanner": args.trivy_image, "images": {}}
    failed = False

    for name, image in scans.items():
        report_path = args.output / f"F01_{name.upper()}_IMAGE_SCAN.json"
        sbom_path = args.output / f"F01_{name.upper()}_SBOM.json"
        report_bytes = run_trivy(args.trivy_image, image, "json", cache)
        sbom_bytes = run_trivy(args.trivy_image, image, "cyclonedx", cache)
        report_text = report_bytes.decode("utf-8")
        report_text, redacted_gpg_keys = re.subn(
            r"GPG_KEY=[A-Za-z0-9+/=]+", "GPG_KEY=[REDACTED]", report_text
        )
        report_bytes = report_text.encode("utf-8")
        report_path.write_bytes(report_bytes)
        sbom_path.write_bytes(sbom_bytes)
        report = json.loads(report_bytes)
        counts: collections.Counter[str] = collections.Counter()
        has_packages = False
        for result in report.get("Results", []):
            packages = result.get("Packages") or []
            vulnerabilities = result.get("Vulnerabilities") or []
            has_packages |= bool(packages or vulnerabilities)
            counts.update(v.get("Severity", "UNKNOWN") for v in vulnerabilities)
        if not report.get("Results") or not has_packages:
            raise RuntimeError(f"No package coverage in Trivy report for {image}")
        if not json.loads(sbom_bytes).get("components"):
            raise RuntimeError(f"Empty Trivy SBOM for {image}")
        java_results = [r for r in report.get("Results", []) if r.get("Type", "").lower() in {"jar", "java-archive"}]
        if name == "keycloak" and not java_results:
            raise RuntimeError("Keycloak Trivy report has no Java archive coverage")
        if counts["CRITICAL"] or counts["HIGH"]:
            failed = True
        summary["images"][name] = {
            "reference": image,
            "reported_digest": report.get("Metadata", {}).get("ImageID"),
            "counts": dict(counts),
            "java_archive_results": len(java_results),
            "redacted_public_gpg_key_fields": redacted_gpg_keys,
            "report": report_path.name,
            "sbom": sbom_path.name,
        }

    (args.output / "F01_IMAGE_SECURITY_SUMMARY.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    return 1 if failed else 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        print(f"image scan failed: {error}", file=sys.stderr)
        raise SystemExit(2)
