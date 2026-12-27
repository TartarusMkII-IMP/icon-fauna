"""Tests for /faunasay, /faunacredits and /faunahelp. Discord is replaced by fakes."""

import asyncio

import discord
import pytest

from tests.conftest import FIXTURES
from tests.test_admin import fake_interaction
from fauna.bot import FaunaBot
from fauna.config import load_config
from fauna.features.help import COMMANDS, build_help
from fauna.features.say import is_owner, say_mentions
from fauna.names import load_materials
from fauna.state import DEFAULT_STATE

OWNER = 87596565149028352


@pytest.fixture
def config(config_path):
    return load_config(config_path)


@pytest.fixture
def bot(config, tmp_path):
    state = {**DEFAULT_STATE, "features": {}, "alerts": {}}
    return FaunaBot(config, load_materials(FIXTURES / "sample_materials.csv"), None, state,
                    {"prices": tmp_path / "p.json", "state": tmp_path / "s.json"})


def run(bot, name, interaction, *args):
    asyncio.run(bot.tree.get_command(name, guild=bot.guild).callback(interaction, *args))


class FakeChannel:
    def __init__(self):
        self.sent = []

    async def send(self, text, allowed_mentions=None):
        self.sent.append((text, allowed_mentions))


# --- /faunasay ---------------------------------------------------------------

def test_owner_check():
    assert is_owner(OWNER, OWNER)
    assert not is_owner(123, OWNER)


def test_say_allows_the_mentions_as_typed():
    mentions = say_mentions()
    assert mentions.everyone and mentions.roles and mentions.users


def test_owner_can_post_as_fauna(bot):
    channel = FakeChannel()
    interaction, log = fake_interaction([], user_id=OWNER)
    run(bot, "faunasay", interaction, channel, "Hello @everyone!")
    assert channel.sent[0][0] == "Hello @everyone!"          # posted exactly as typed
    assert channel.sent[0][1].everyone is True
    assert log == [("Posted.", None, True)]                    # confirmation only he sees


def test_anyone_else_is_refused(bot, config):
    channel = FakeChannel()
    interaction, log = fake_interaction([config["roles"]["moderator"]], user_id=123)
    run(bot, "faunasay", interaction, channel, "Hi")
    assert channel.sent == []
    assert log == [("Sorry, this command is for the owner only.", None, True)]


def test_say_switched_off(bot):
    bot.state["features"]["faunasay"] = False
    channel = FakeChannel()
    interaction, log = fake_interaction([], user_id=OWNER)
    run(bot, "faunasay", interaction, channel, "Hi")
    assert channel.sent == []
    assert log == [("This function is currently disabled.", None, True)]


# --- /faunacredits -----------------------------------------------------------

def test_credits_text_comes_from_config(bot):
    bot.config["credits"]["text"] = "Thanks to everyone!"  # as if edited in config.toml
    interaction, log = fake_interaction([])
    run(bot, "faunacredits", interaction)
    assert log == [("Thanks to everyone!", None, False)]   # public


def test_credits_switched_off(bot):
    bot.state["features"]["faunacredits"] = False
    interaction, log = fake_interaction([])
    run(bot, "faunacredits", interaction)
    assert log == [("This function is currently disabled.", None, True)]


# --- /faunahelp --------------------------------------------------------------

def test_ordinary_member_gets_one_message(config):
    messages = build_help([123], 42, config)
    assert len(messages) == 1
    assert messages[0] == (
        "**Commands**\n"
        "**/mat** [ticker] [market]: Look up the 7-day price and volume of a material. "
        "Example: `/mat rat nc1`\n"
        "**/arch** [name]: Post a saved response from the archive.\n"
        "**/archlist**: List the responses in the archive.\n"
        "**/report**: Send a private report to the moderators. To report a message, right-click it "
        "(on a phone, press and hold), then Apps.\n"
        "**/faunastatus**: Show the price data status and feature switches.\n"
        "**/faunacredits**: Show the credits.\n"
        "**/faunahelp**: Show this list."
    )


def test_moderator_gets_a_second_message(config):
    messages = build_help([config["roles"]["moderator"]], 42, config)
    assert len(messages) == 2
    assert messages[0].startswith("**Commands**")
    second = messages[1]
    assert second.startswith("**Moderator commands**")
    for name in ("mat", "faunacredits", "faunahelp", "faunastatus", "faunapull", "faunatoggle",
                 "arch", "archlist", "archadd", "archedit", "archremove"):
        assert f"**/{name}**" in second
    assert "/faunasay" not in "".join(messages)  # not for moderators who are not the owner


def test_owner_who_is_moderator_sees_faunasay_in_the_second_message(config):
    messages = build_help([config["roles"]["moderator"]], OWNER, config)
    assert len(messages) == 2
    assert "**/faunasay** [channel] [text]: Post a message as Fauna." in messages[1]


def test_owner_who_is_not_moderator_gets_faunasay_on_its_own(config):
    messages = build_help([], OWNER, config)
    assert messages[1].startswith("**Owner command**")
    assert "/faunasay" in messages[1] and "/faunastatus" not in messages[1]


def test_archive_editor_gets_only_the_three_archive_commands(config):
    config["roles"]["archive_editor"] = 555
    public, editor = build_help([555], 42, config)
    assert public == build_help([], 42, config)[0]
    assert [line.split("**")[1] for line in editor.split("\n")] == [
        "Archive editor commands", "/archadd", "/archedit", "/archremove"]


def test_a_moderator_who_is_also_an_editor_sees_nothing_twice(config):
    config["roles"]["archive_editor"] = 555
    moderator = config["roles"]["moderator"]
    assert build_help([555, moderator], 42, config) == build_help([moderator], 42, config)


def test_owner_who_is_an_editor_gets_both(config):
    config["roles"]["archive_editor"] = 555
    messages = build_help([555], OWNER, config)
    assert len(messages) == 3 and "/archadd" in messages[1] and "/faunasay" in messages[2]


def test_every_registered_command_is_in_the_help_table(bot):
    """Guards against adding a command later and forgetting its help row.

    Only slash commands: the right-click command is explained in the line of /report.
    """
    registered = {command.name for command in bot.tree.get_commands(
        guild=bot.guild, type=discord.AppCommandType.chat_input)}
    assert registered == {row.name for row in COMMANDS}


def test_every_help_message_fits_in_one_discord_message(config):
    """The longest case: the owner, who is also a moderator."""
    for message in build_help([config["roles"]["moderator"]], OWNER, config):
        assert len(message) <= 2000


def test_help_is_ephemeral_and_second_message_is_a_followup(bot, config):
    interaction, log = fake_interaction([config["roles"]["moderator"]])
    run(bot, "faunahelp", interaction)
    assert len(log) == 2 and all(ephemeral for _, _, ephemeral in log)


def test_help_switched_off(bot):
    bot.state["features"]["faunahelp"] = False
    interaction, log = fake_interaction([])
    run(bot, "faunahelp", interaction)
    assert log == [("This function is currently disabled.", None, True)]
