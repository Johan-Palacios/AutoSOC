"""Scan all local Git history with Gitleaks without network or repository mutation."""
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
subprocess.run(
    [
        "docker", "run", "--rm", "--pull", "never", "--network", "none",
        "-v", str(ROOT) + ":/repo:ro", "zricethezav/gitleaks:v8.30.0",
        "git", "/repo", "--gitleaks-ignore-path", "/repo/.gitleaksignore",
        "--log-opts=--all", "--redact=100", "--no-banner",
    ],
    check=True,
)
