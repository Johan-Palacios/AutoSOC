from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "infrastructure"))

import pytest

from autosoc_infra.paths import f01_private_dir, f01_tool_cache


def test_f01_uses_legacy_private_runtime_without_moving_it(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    legacy = root / "infrastructure" / "f01" / ".runtime"
    legacy.mkdir(parents=True)
    (legacy / "lab.env").write_text("secret remains private", encoding="utf-8")
    current = root / "infrastructure" / ".runtime"
    current.mkdir()

    monkeypatch.delenv("AUTOSOC_F01_PRIVATE_DIR", raising=False)
    assert f01_private_dir(root) == legacy.resolve()
    assert (legacy / "lab.env").is_file()
    assert list(current.iterdir()) == []


def test_f01_refuses_two_runtimes_with_credentials(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    current = root / "infrastructure" / ".runtime"
    legacy = root / "infrastructure" / "f01" / ".runtime"
    current.mkdir(parents=True)
    legacy.mkdir(parents=True)
    (current / "api.url").touch()
    (legacy / "lab.env").touch()
    monkeypatch.delenv("AUTOSOC_F01_PRIVATE_DIR", raising=False)

    with pytest.raises(RuntimeError, match="explicitly"):
        f01_private_dir(root)


def test_explicit_f01_runtime_override_wins(tmp_path, monkeypatch):
    selected = tmp_path / "private-runtime"
    monkeypatch.setenv("AUTOSOC_F01_PRIVATE_DIR", str(selected))

    assert f01_private_dir(tmp_path / "repo") == selected.resolve()


def test_f01_tool_cache_reuses_legacy_directory(tmp_path):
    root = tmp_path / "repo"
    legacy = root / "infrastructure" / "f01" / ".runtime"
    legacy.mkdir(parents=True)

    assert f01_tool_cache(root) == legacy.resolve()
