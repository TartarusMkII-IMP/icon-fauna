"""Tests for loading and checking config.toml."""

import pytest

from fauna.config import ConfigError, load_config, token_is_placeholder


def test_example_config_is_valid(example_config_path):
    """The committed template loads without problems."""
    config = load_config(example_config_path)
    assert config["prices"]["default_market"] == "IC1"
    assert config["cooldowns"]["mat"] == 20
    assert config["prices"]["target_share"] == 0.10


def test_placeholder_token_is_noticed(example_config_path):
    """The template's token is the placeholder, which Step 2 will refuse to connect with."""
    assert token_is_placeholder(load_config(example_config_path))


def test_missing_file_explains_how_to_fix(tmp_path):
    with pytest.raises(ConfigError, match="config.example.toml"):
        load_config(tmp_path / "config.toml")


def test_missing_setting_is_named(example_config_path):
    """Removing a setting gives a message that names it."""
    text = example_config_path.read_text(encoding="utf-8")
    example_config_path.write_text(text.replace("mat = 20\n", ""), encoding="utf-8")
    with pytest.raises(ConfigError, match=r"\[cooldowns\] mat is missing"):
        load_config(example_config_path)


def test_wrong_kind_of_value_is_explained(example_config_path):
    """An ID written in quotes (text) instead of as a number is caught."""
    text = example_config_path.read_text(encoding="utf-8")
    text = text.replace("moderator = 1579104065642569829", 'moderator = "1579104065642569829"')
    example_config_path.write_text(text, encoding="utf-8")
    with pytest.raises(ConfigError, match=r"\[roles\] moderator should be a Discord ID"):
        load_config(example_config_path)


def test_unknown_market_is_caught(example_config_path):
    text = example_config_path.read_text(encoding="utf-8")
    example_config_path.write_text(text.replace('"IC1"', '"XX9"'), encoding="utf-8")
    with pytest.raises(ConfigError, match="not a known market"):
        load_config(example_config_path)


def test_market_in_lowercase_is_accepted(example_config_path):
    text = example_config_path.read_text(encoding="utf-8")
    example_config_path.write_text(text.replace('"IC1"', '"nc1"'), encoding="utf-8")
    assert load_config(example_config_path)["prices"]["default_market"] == "NC1"


def test_broken_toml_is_explained_without_showing_the_token(example_config_path):
    """A typo in the file gives a plain message, and the token's value never appears in it."""
    text = example_config_path.read_text(encoding="utf-8")
    text = text.replace('token = "PASTE_TOKEN_HERE"', 'token = "secret-value-123"\nbroken line')
    example_config_path.write_text(text, encoding="utf-8")
    with pytest.raises(ConfigError, match="written wrongly") as caught:
        load_config(example_config_path)
    assert "secret-value-123" not in str(caught.value)


def test_all_problems_listed_at_once(example_config_path):
    text = example_config_path.read_text(encoding="utf-8")
    text = text.replace("mat = 20\n", "").replace("force_pull = 20\n", "")
    example_config_path.write_text(text, encoding="utf-8")
    with pytest.raises(ConfigError, match=r"2 problem\(s\)"):
        load_config(example_config_path)
