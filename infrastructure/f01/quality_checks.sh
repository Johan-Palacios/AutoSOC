#!/usr/bin/env bash
# Shared backend quality gates. Run from repository root.
set -euo pipefail
python_bin="apps/api/.venv/bin/python"
uv_bin="${AUTOSOC_UV_BIN:-apps/api/.venv/bin/uv}"
quality_bin="infrastructure/f01/.runtime/quality/bin"

"$uv_bin" lock --project apps/api --check
"$quality_bin/ruff" check apps/api/src apps/api/tests
"$quality_bin/ruff" format --check apps/api/src apps/api/tests
"$quality_bin/mypy" --follow-imports=silent --ignore-missing-imports apps/api/src/autosoc/domain
"$python_bin" infrastructure/f01/checks.py --lab --junit "${AUTOSOC_JUNIT_PATH:-/tmp/autosoc-f01-junit.xml}"
"$python_bin" -c 'import sys,xml.etree.ElementTree as e; s=e.parse(sys.argv[1]).getroot(); tests=list(s.iter("testsuite")); assert tests and sum(int(x.get("tests",0)) for x in tests)>0 and not any(int(x.get(k,0)) for x in tests for k in ("skipped","errors","failures")), "PostgreSQL regression was incomplete"' "${AUTOSOC_JUNIT_PATH:-/tmp/autosoc-f01-junit.xml}"
