"""Repository and private runtime path resolution.

Runtime folders are ignored local state. When a repository layout changes, this
module allows an existing checkout to keep using its legacy runtime without
moving credentials, volumes, caches, or generated identity-provider files.
"""

from __future__ import annotations

import os
from pathlib import Path


def f01_private_dir(repository_root: Path) -> Path:
    """Return the configured F01 private directory, refusing ambiguous state."""
    override = os.environ.get("AUTOSOC_F01_PRIVATE_DIR")
    if override:
        return Path(override).expanduser().resolve()

    current = repository_root / "infrastructure" / ".runtime"
    legacy = repository_root / "infrastructure" / "f01" / ".runtime"

    def has_credentials(path: Path) -> bool:
        if not path.is_dir():
            return False
        markers = (
            "lab.env",
            "api.url",
            "bootstrap.url",
            "migrator.url",
            "worker.url",
            "secrets.json",
            "bff-secret",
            "session-key",
            "compose.json",
        )
        return (
            any((path / name).is_file() for name in markers)
            or any(path.glob("*.url"))
            or any(path.glob("**/*.url"))
            or any(path.glob("**/*.pem"))
            or any(path.glob("**/*.key"))
        )

    current_has_data = has_credentials(current)
    legacy_has_data = has_credentials(legacy)
    if current_has_data and legacy_has_data:
        raise RuntimeError(
            "Both current and legacy F01 runtimes contain credentials; set "
            "AUTOSOC_F01_PRIVATE_DIR explicitly to select one."
        )
    if legacy_has_data:
        return legacy.resolve()
    return current.resolve()


def f01_tool_cache(repository_root: Path) -> Path:
    """Select existing local tool caches without changing private DB state."""
    current = repository_root / "infrastructure" / ".runtime"
    legacy = repository_root / "infrastructure" / "f01" / ".runtime"
    cache_names = ("quality", "node", "nss-tools", "trivy-cache")
    current_has_cache = any((current / name).is_dir() for name in cache_names)
    legacy_has_cache = any((legacy / name).is_dir() for name in cache_names)
    if current_has_cache:
        return current.resolve()
    if legacy_has_cache:
        return legacy.resolve()
    if current.is_dir():
        return current.resolve()
    if legacy.is_dir():
        return legacy.resolve()
    return current.resolve()
