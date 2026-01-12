import pytest

from lucidriver.engines_registry import (
    load_engines_registry,
    save_engines_registry,
    handle_engines_add,
    handle_engines_remove,
    handle_engines_list
)


def test_load_engine_registry_missing(tmp_path):
    with pytest.raises(RuntimeError):
        load_engines_registry(tmp_path / "config.json")

def test_add_engine(tmp_path):
    registry_path = tmp_path / "config.json"
    handle_engines_add(registry_path, "sf", "./stockfish")

    data = load_engines_registry(registry_path)
    assert data["sf"] == ["./stockfish"]

def test_remove_engine(tmp_path):
    registry_path = tmp_path / "config.json"
    save_engines_registry(registry_path, {"sf": ["./stockfish"]})

    handle_engines_remove(registry_path, "sf")
    data = load_engines_registry(registry_path)

    assert "sf" not in data

def test_remove_nonexistent_engine(tmp_path):
    registry_path = tmp_path / "config.json"
    save_engines_registry(registry_path, {})

    with pytest.raises(RuntimeError):
        handle_engines_remove(registry_path, "lc0")

def test_list_engines_registry_empty(tmp_path, capsys):
    registry_path = tmp_path / "config.json"
    # No config file exists yet
    with pytest.raises(RuntimeError):
        handle_engines_list(registry_path)

def test_list_after_add(tmp_path, capsys):
    registry_path = tmp_path / "config.json"
    handle_engines_add(registry_path, "sf", "./stockfish")
    handle_engines_list(registry_path)

    captured = capsys.readouterr().out
    lines = captured.splitlines()
    assert any(line.strip() == "sf:" for line in lines)
    assert "./stockfish" in captured

