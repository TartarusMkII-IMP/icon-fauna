"""Tests for the saved state file (data/state.json)."""

import json

import pytest

from fauna.state import DEFAULT_STATE, load_state, save_state


def test_first_run_starts_from_defaults(tmp_path):
    assert load_state(tmp_path / "state.json") == DEFAULT_STATE


def test_state_survives_a_save_and_reload(tmp_path):
    path = tmp_path / "state.json"
    state = load_state(path)
    state["status"] = "stale"
    state["last_pull_ok"] = False
    save_state(path, state)
    assert load_state(path)["status"] == "stale"
    assert load_state(path)["last_pull_ok"] is False
    assert not (tmp_path / "state.json.tmp").exists()  # no leftover temporary file


def test_damaged_file_falls_back_to_defaults(tmp_path):
    path = tmp_path / "state.json"
    path.write_text("{not json", encoding="utf-8")
    assert load_state(path) == DEFAULT_STATE


def test_unknown_keys_are_dropped(tmp_path):
    """Only the allowed keys are kept, so nothing else can creep into the saved state."""
    path = tmp_path / "state.json"
    path.write_text('{"status": "healthy", "something_else": 1}', encoding="utf-8")
    state = load_state(path)
    assert state["status"] == "healthy"
    assert "something_else" not in state


@pytest.mark.parametrize("saved, expected", [
    ({"matemojis": False, "mat": False}, {"ticker-emojis": False, "mat": False}),
    ({"matemojis": True}, {"ticker-emojis": True}),
    ({"matemojis": False, "ticker-emojis": True}, {"ticker-emojis": True}),  # the new name wins
    ({"mat": False}, {"mat": False}),
])
def test_a_renamed_switch_keeps_its_setting(tmp_path, saved, expected):
    path = tmp_path / "state.json"
    path.write_text(json.dumps({"features": saved}), encoding="utf-8")
    assert load_state(path)["features"] == expected
    assert DEFAULT_STATE["features"] == {}
