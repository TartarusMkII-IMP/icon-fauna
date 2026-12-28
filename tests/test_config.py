"""Tests for loading and checking the three settings files: config.toml, server.toml, token.toml."""

import subprocess
import tomllib

import pytest

from tests.conftest import PROJECT_DIR
from fauna.config import ConfigError, load_config, token_is_placeholder

SECRET = "secret-value-123"
SERVER_FILES = ("server.test.toml", "server.icon.toml")


def edit(path, old, new):
    """Replace some text in a settings file. The text must be there exactly once."""
    text = path.read_text(encoding="utf-8")
    assert text.count(old) == 1
    path.write_text(text.replace(old, new), encoding="utf-8")


def problem_with(config_path) -> str:
    """The message Fauna gives for these files. It must never show the token."""
    with pytest.raises(ConfigError) as caught:
        load_config(config_path)
    assert SECRET not in str(caught.value)
    return str(caught.value)


def test_committed_files_are_valid(config_path):
    """The files on GitHub load without problems, and come together in one table."""
    config = load_config(config_path)
    assert config["prices"]["default_market"] == "IC1"
    assert config["cooldowns"]["mat"] == 20
    assert config["prices"]["target_share"] == 0.10
    assert config["discord"] == {"guild_id": 544207942669303809, "token": "PASTE_TOKEN_HERE"}
    assert config["channels"]["reports"] == 1585141648738877532
    assert config["roles"]["moderator"] == 1579104065642569829
    assert config["users"]["owner"] == 87596565149028352


def test_placeholder_token_is_noticed(config_path):
    """The example's token is the placeholder, which Fauna refuses to connect with."""
    assert token_is_placeholder(load_config(config_path))
    edit(config_path.with_name("token.toml"), "PASTE_TOKEN_HERE", SECRET)
    config = load_config(config_path)
    assert not token_is_placeholder(config) and config["discord"]["token"] == SECRET


# --- The three files ------------------------------------------------------------

@pytest.mark.parametrize("name, advice", [
    ("config.toml", "Pull the newest version"),
    ("server.toml", "Copy server.test.toml"),
    ("token.toml", "Copy token.example.toml"),
])
def test_missing_file_explains_how_to_fix(config_path, name, advice):
    config_path.with_name(name).unlink()
    message = problem_with(config_path)
    assert "1 problem(s)" in message and f"{name} is missing" in message and advice in message


@pytest.mark.parametrize("content", [
    f'token = {SECRET}', f'token = "{SECRET}', SECRET, f'token = ["{SECRET}"]', "", 'token = ""',
    f'token = "{SECRET}"\ntoken = "{SECRET}"', f'"{SECRET}" = 1', f'[{SECRET}]\n[{SECRET}]',
])
def test_wrong_token_file_never_shows_what_is_in_it(config_path, content):
    config_path.with_name("token.toml").write_text(content, encoding="utf-8")
    message = problem_with(config_path)
    assert "token.toml" in message and "It should hold one line" in message


def test_token_file_saved_in_another_way(config_path):
    """Some editors add an invisible marker, which is fine. Another kind of text file is explained."""
    path = config_path.with_name("token.toml")
    path.write_text(f'token = "{SECRET}"', encoding="utf-8-sig")
    assert load_config(config_path)["discord"]["token"] == SECRET
    path.write_text(f'token = "{SECRET}"', encoding="utf-16")
    assert "token.toml could not be read" in problem_with(config_path)


def test_id_placeholder_is_named(config_path):
    edit(config_path.with_name("server.toml"), "guild_id = 544207942669303809", "guild_id = 0")
    assert "server.toml: [discord] guild_id is still the placeholder" in problem_with(config_path)


@pytest.mark.parametrize("name", ["config.toml", "server.toml", *SERVER_FILES])
@pytest.mark.parametrize("line", [
    'token = "{}"', '  Token="{}"', '# token = "{}"', "token = {}", 'discord.token = "{}"',
])
def test_a_token_in_a_file_for_github_stops_fauna(config_path, name, line):
    path = config_path.with_name(name)
    before = path.read_text(encoding="utf-8") if path.exists() else ""
    path.write_text(line.format(SECRET) + "\n" + before, encoding="utf-8")
    message = problem_with(config_path)
    assert f"There is a bot token in {name}" in message and "Move the token to token.toml" in message
    assert "Move it to config.toml" not in message


def test_a_token_in_the_example_file_stops_fauna(config_path):
    path = config_path.with_name("token.example.toml")
    path.write_text(f'token = "{SECRET}"', encoding="utf-8")
    assert "There is a bot token in token.example.toml" in problem_with(config_path)


def test_sections_in_the_wrong_file_are_refused(config_path):
    """Otherwise two files could disagree, and it would not be clear which one counts."""
    with open(config_path, "a", encoding="utf-8") as file:
        file.write("\n[channels]\nadmin = 5\n")
    with open(config_path.with_name("server.toml"), "a", encoding="utf-8") as file:
        file.write("\n[cooldowns]\nmat = 5\n")
    message = problem_with(config_path)
    assert "config.toml: [channels] does not belong in this file" in message
    assert "server.toml: cooldowns does not belong in this file" in message


def test_archive_editor_role_is_optional_but_must_be_an_id(config_path):
    server = config_path.with_name("server.toml")
    assert "archive_editor" not in load_config(config_path)["roles"]
    edit(server, "# archive_editor = 0", "archive_editor = 555")
    assert load_config(config_path)["roles"]["archive_editor"] == 555
    for wrong in ("0", '"555"'):
        edit(server, "archive_editor = 555", f"archive_editor = {wrong}")
        assert "[roles] archive_editor should be a Discord ID" in problem_with(config_path)
        edit(server, f"archive_editor = {wrong}", "archive_editor = 555")


def test_problems_in_several_files_are_listed_together(config_path):
    edit(config_path, "mat = 20\n", "")
    config_path.with_name("server.toml").unlink()
    config_path.with_name("token.toml").write_text("", encoding="utf-8")
    assert "3 problem(s)" in problem_with(config_path)


def test_both_server_files_have_the_same_ids():
    """So neither falls behind when a new ID is added, also one that is switched off with a #."""
    def ids(name):
        text = (PROJECT_DIR / name).read_text(encoding="utf-8")
        settings = tomllib.loads(text)
        switched_off = {line.split("=")[0] for line in text.splitlines()
                        if line.startswith("# ") and " = " in line}
        return {(section, key) for section in settings for key in settings[section]}, switched_off
    assert ids(SERVER_FILES[0]) == ids(SERVER_FILES[1])


def test_icon_file_only_misses_the_ids_that_are_not_known(config_path):
    icon = (PROJECT_DIR / "server.icon.toml").read_text(encoding="utf-8")
    config_path.with_name("server.toml").write_text(
        icon.replace("guild_id = 0", "guild_id = 1").replace("reports = 0", "reports = 2"),
        encoding="utf-8")
    assert load_config(config_path)["discord"]["guild_id"] == 1


def test_git_ignores_the_two_private_files_only():
    def ignored(name):
        return subprocess.run(["git", "check-ignore", "--no-index", "-q", name],
                              cwd=PROJECT_DIR).returncode == 0
    assert all(ignored(name) for name in ("token.toml", "server.toml", "token2.toml",
                                          "token - Copy.toml", "token.toml.txt"))
    assert not any(ignored(name) for name in ("config.toml", "token.example.toml", *SERVER_FILES))


# --- The settings themselves -----------------------------------------------------


def test_missing_setting_is_named(config_path):
    """Removing a setting gives a message that names it."""
    text = config_path.read_text(encoding="utf-8")
    config_path.write_text(text.replace("mat = 20\n", ""), encoding="utf-8")
    with pytest.raises(ConfigError, match=r"\[cooldowns\] mat is missing"):
        load_config(config_path)


def test_wrong_kind_of_value_is_explained(config_path):
    """An ID written in quotes (text) instead of as a number is caught."""
    edit(config_path.with_name("server.toml"),
         "moderator = 1579104065642569829", 'moderator = "1579104065642569829"')
    with pytest.raises(ConfigError, match=r"\[roles\] moderator should be a Discord ID"):
        load_config(config_path)


def test_unknown_market_is_caught(config_path):
    text = config_path.read_text(encoding="utf-8")
    config_path.write_text(text.replace('"IC1"', '"XX9"'), encoding="utf-8")
    with pytest.raises(ConfigError, match="not a known market"):
        load_config(config_path)


def test_market_in_lowercase_is_accepted(config_path):
    text = config_path.read_text(encoding="utf-8")
    config_path.write_text(text.replace('"IC1"', '"nc1"'), encoding="utf-8")
    assert load_config(config_path)["prices"]["default_market"] == "NC1"


@pytest.mark.parametrize("name", ["config.toml", "server.toml"])
def test_broken_toml_is_explained(config_path, name):
    """A typo in a file gives a plain message with the line number."""
    path = config_path.with_name(name)
    path.write_text("broken line\n" + path.read_text(encoding="utf-8"), encoding="utf-8")
    message = problem_with(config_path)
    assert f"{name} could not be read" in message and "line 1" in message


def test_all_problems_listed_at_once(config_path):
    text = config_path.read_text(encoding="utf-8")
    text = text.replace("mat = 20\n", "").replace("force_pull = 20\n", "")
    config_path.write_text(text, encoding="utf-8")
    with pytest.raises(ConfigError, match=r"2 problem\(s\)"):
        load_config(config_path)
