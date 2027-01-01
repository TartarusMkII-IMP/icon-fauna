"""The small amount Fauna remembers between restarts, kept in data/state.json.

Allowed contents (and nothing else): the price data status, when the last pull happened and
whether it worked, which features are switched on or off (Step 4), and which alerts were
already posted (Step 5), and whether Fauna is running. No message content, member lists or command history, ever.
"""

import copy
import json
import logging
import os
from pathlib import Path

log = logging.getLogger("fauna")

# What a brand-new state looks like. Later steps fill in "features" and "alerts".
DEFAULT_STATE = {
    "status": None,            # "healthy", "stale" or "failed" (None until first worked out)
    "last_pull_time": None,    # when the last pull was attempted, as text like 2026-12-06T12:00:00+00:00
    "last_pull_ok": None,      # True if that pull worked, False if it failed, None if never tried
    "features": {},            # feature on/off switches (Step 4)
    "alerts": {},              # which alerts were already posted (Step 5)
    "running": False,          # True while she is online; still True at a start = unexpected stop
}

# Switches that got a new name: {old name: new name}. Their saved setting moves along with them.
RENAMED_FEATURES = {"matemojis": "ticker-emojis"}


def load_state(path: Path) -> dict:
    """Read state.json, filling in anything missing with the defaults.

    If the file does not exist yet (first run), start from the defaults.
    If it is damaged (cannot be read as JSON), log the error and start from the defaults,
    so Fauna keeps running instead of crashing.
    """
    state = copy.deepcopy(DEFAULT_STATE)
    if not path.exists():
        return state
    try:
        with open(path, encoding="utf-8") as file:
            saved = json.load(file)
        if not isinstance(saved, dict):
            raise ValueError("state.json does not hold a JSON object")
    except (OSError, ValueError) as error:
        log.error("Could not read %s, starting with a fresh state: %s", path, error)
        return state
    # Only keep the keys we know about, so nothing unexpected creeps in.
    for key in DEFAULT_STATE:
        if key in saved:
            state[key] = saved[key]
    # A switch that was off before it got a new name has to stay off.
    for old, new in RENAMED_FEATURES.items():
        if old in state["features"]:
            setting = state["features"].pop(old)
            state["features"].setdefault(new, setting)
    return state


def save_state(path: Path, state: dict) -> None:
    """Write the state to state.json safely.

    We first write to a temporary file, then swap it in with one step (os.replace).
    That way a crash in the middle never leaves a half-written state.json behind.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_name(path.name + ".tmp")
    with open(temp_path, "w", encoding="utf-8") as file:
        json.dump(state, file, indent=2)
    os.replace(temp_path, path)


def feature_enabled(state: dict, feature: str) -> bool:
    """True if a feature is switched on. Every feature is on unless a moderator switched it off."""
    return state.get("features", {}).get(feature, True) is not False
