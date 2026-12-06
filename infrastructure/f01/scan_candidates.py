"""Offline Gitleaks on Git candidates, excluding ignored private runtimes."""
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
target=Path(tempfile.mkdtemp(prefix="autosoc-f01-scan-"))
names=subprocess.check_output(["git","ls-files","--cached","--others","--exclude-standard","-z"],cwd=ROOT).decode().split("\0")
count=size=0
for name in names:
    if not name:
        continue
    source=ROOT/name
    destination=target/name
    if source.is_file() or source.is_symlink():
        destination.parent.mkdir(parents=True,exist_ok=True)
        if source.is_symlink():
            destination.write_text(os.readlink(source))
        else:
            shutil.copyfile(source,destination)
        count+=1
        size+=destination.stat().st_size
print("Candidate files:",count,"Bytes:",size,flush=True)
subprocess.run(["docker","run","--rm","--pull","never","--network","none",
                "-v",str(target)+":/scan:ro","zricethezav/gitleaks:v8.30.0",
                "dir","/scan","--redact=100","--no-banner"],check=True)
