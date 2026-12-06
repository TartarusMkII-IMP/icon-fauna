"""Shared helpers for the tests: where the sample files are, and a ready-made valid config."""

import shutil
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"
PROJECT_DIR = Path(__file__).parent.parent


@pytest.fixture
def example_config_path(tmp_path):
    """A copy of config.example.toml in a temporary folder, to load or edit in a test."""
    path = tmp_path / "config.toml"
    shutil.copy(PROJECT_DIR / "config.example.toml", path)
    return path
