from autosoc_lab.contracts import runtime_dir


def test_runtime_uses_existing_legacy_lab_directory(tmp_path, monkeypatch):
    monkeypatch.delenv("F00_RUNTIME_DIR", raising=False)
    monkeypatch.setattr("autosoc_lab.contracts.LAB", tmp_path / "experiments" / "lab")
    monkeypatch.setattr("autosoc_lab.contracts.ROOT", tmp_path)
    legacy = tmp_path / "experiments" / "f00" / ".runtime"
    (legacy / "lab.env").parent.mkdir(parents=True)
    (legacy / "lab.env").touch()

    assert runtime_dir() == legacy.resolve()


def test_runtime_override_is_explicit(tmp_path, monkeypatch):
    selected = tmp_path / "private-lab"
    monkeypatch.setenv("F00_RUNTIME_DIR", str(selected))

    assert runtime_dir() == selected.resolve()
