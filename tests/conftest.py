"""Shared helpers for the tests: where the sample files are, and a ready-made valid config."""

import shutil
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"
PROJECT_DIR = Path(__file__).parent.parent


@pytest.fixture
def config_path(tmp_path):
    """The three settings files in a temporary folder, to load or edit in a test.

    Returns the path of config.toml. The other two are made the way the first-run guide says: from
    the test server's file and the example token file.
    """
    path = tmp_path / "config.toml"
    shutil.copy(PROJECT_DIR / "config.toml", path)
    shutil.copy(PROJECT_DIR / "server.test.toml", tmp_path / "server.toml")
    shutil.copy(PROJECT_DIR / "token.example.toml", tmp_path / "token.toml")
    return path
