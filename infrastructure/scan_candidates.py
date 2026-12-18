"""Offline Gitleaks on Git candidates, excluding ignored private runtimes."""
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAMES = subprocess.check_output(
    ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"], cwd=ROOT
).decode().split("\0")

with tempfile.TemporaryDirectory(prefix="autosoc-f01-scan-") as temporary:
    target = Path(temporary)
    count = size = 0
    for name in NAMES:
        if not name:
            continue
        source = ROOT / name
        destination = target / name
        if source.is_file() or source.is_symlink():
            destination.parent.mkdir(parents=True, exist_ok=True)
            if source.is_symlink():
                destination.write_text(os.readlink(source), encoding="utf-8")
            else:
                shutil.copyfile(source, destination)
            count += 1
            size += destination.stat().st_size
    print("Candidate files:", count, "Bytes:", size, flush=True)
    subprocess.run(
        [
            "docker", "run", "--rm", "--pull", "never", "--network", "none",
            "-v", str(target) + ":/scan:ro", "zricethezav/gitleaks:v8.30.0",
            "dir", "/scan", "--gitleaks-ignore-path", "/scan/.gitleaksignore",
            "--redact=100", "--no-banner",
        ],
        check=True,
    )
