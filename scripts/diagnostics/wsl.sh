#!/usr/bin/env bash
set -u
uname -rm
cat /etc/os-release
lscpu | sed -n '1,24p'
free -h
df -h .
lsblk -o NAME,SIZE,TYPE,FSTYPE
ps -p 1 -o comm=
sysctl vm.max_map_count
if command -v wslinfo >/dev/null; then wslinfo --networking-mode; fi
ss -H -lntu | awk '{print $1, $5}' | sed -E 's/([0-9]{1,3}\.){3}[0-9]{1,3}/ADDRESS/g; s/\[[^]]+\]/[ADDRESS]/g' | sort -u
if command -v nvidia-smi >/dev/null; then
    nvidia-smi --query-gpu=name,memory.total,memory.free,driver_version --format=csv
fi
git --version
python3 --version
if command -v node >/dev/null; then node --version; fi
if command -v docker >/dev/null; then docker version; docker compose version; fi
