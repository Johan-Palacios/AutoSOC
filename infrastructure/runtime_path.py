"""Print a resolved private runtime path for shell scripts and runbooks."""

from __future__ import annotations

import argparse
from pathlib import Path

from autosoc_infra.paths import f01_private_dir, f01_tool_cache


ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runtime", choices=("f01", "f01-tools"))
    args = parser.parse_args()
    path = f01_private_dir(ROOT) if args.runtime == "f01" else f01_tool_cache(ROOT)
    print(path)


if __name__ == "__main__":
    main()
