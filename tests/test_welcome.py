"""Tests for the welcome post. Discord is replaced by small fake objects."""

import asyncio
from types import SimpleNamespace

import pytest

from tests.conftest import FIXTURES
from fauna.bot import FaunaBot
from fauna.config import load_config
from fauna.features.welcome import build_welcome, welcome_mentions
from fauna.names import load_materials
from fauna.state import DEFAULT_STATE, feature_enabled

NEW_MEMBER_ID = 111222333444555666


@pytest.fixture
def config(example_config_path):
    return load_config(example_config_path)


def fresh_state():
    return {**DEFAULT_STATE, "features": {}}


def test_welcome_text_has_mention_and_rules_link(config):
    text = build_welcome(NEW_MEMBER_ID, False, fresh_state(), config)
    assert text.startswith(f"Hello <@{NEW_MEMBER_ID}>, welcome to the Insitor Cooperative")
    assert f"Our rules are here: <#{config['channels']['rules']}>." in text
    assert "[ICON] TartarusMkII | IMP" in text


def test_bots_are_not_welcomed(config):
    assert build_welcome(NEW_MEMBER_ID, True, fresh_state(), config) is None


def test_switched_off_sends_nothing(config):
    state = fresh_state()
    state["features"]["welcome"] = False
    assert build_welcome(NEW_MEMBER_ID, False, state, config) is None


def test_features_are_on_unless_switched_off():
    assert feature_enabled(fresh_state(), "welcome")
    assert feature_enabled({"features": {"welcome": True}}, "welcome")
    assert not feature_enabled({"features": {"welcome": False}}, "welcome")


def test_only_the_new_member_can_be_pinged():
    member = SimpleNamespace(id=NEW_MEMBER_ID)
    mentions = welcome_mentions(member)
    assert mentions.everyone is False
    assert mentions.roles is False
    assert mentions.users == [member]


# --- The Discord part, with fakes ------------------------------------------

class FakeChannel:
    """Stands in for a Discord channel and remembers what was sent."""

    def __init__(self):
        self.sent = []

    async def send(self, text, allowed_mentions=None):
        self.sent.append((text, allowed_mentions))


@pytest.fixture
def bot_and_channel(config, tmp_path, monkeypatch):
    bot = FaunaBot(config, load_materials(FIXTURES / "sample_materials.csv"), None, fresh_state(),
                   {"prices": tmp_path / "p.json", "state": tmp_path / "s.json"})
    channel = FakeChannel()
    monkeypatch.setattr(bot, "get_channel",
                        lambda cid: channel if cid == config["channels"]["welcome"] else None)
    return bot, channel


def join(bot, member):
    """Pretend Discord told Fauna that someone joined."""
    for listener in bot.extra_events["on_member_join"]:
        asyncio.run(listener(member))


def fake_member(config, is_bot=False, guild_id=None):
    return SimpleNamespace(id=NEW_MEMBER_ID, bot=is_bot,
                           guild=SimpleNamespace(id=guild_id or config["discord"]["guild_id"]))


def test_join_posts_in_welcome_channel(bot_and_channel, config):
    bot, channel = bot_and_channel
    member = fake_member(config)
    join(bot, member)
    assert len(channel.sent) == 1
    text, mentions = channel.sent[0]
    assert f"<@{NEW_MEMBER_ID}>" in text
    assert mentions.users == [member] and mentions.everyone is False


def test_bot_joining_is_ignored(bot_and_channel, config):
    bot, channel = bot_and_channel
    join(bot, fake_member(config, is_bot=True))
    assert channel.sent == []


def test_other_server_is_ignored(bot_and_channel, config):
    bot, channel = bot_and_channel
    join(bot, fake_member(config, guild_id=999))
    assert channel.sent == []


def test_rejoining_is_welcomed_again(bot_and_channel, config):
    bot, channel = bot_and_channel
    join(bot, fake_member(config))
    join(bot, fake_member(config))
    assert len(channel.sent) == 2


def test_missing_channel_is_logged_not_crashed(bot_and_channel, config, monkeypatch, caplog):
    bot, channel = bot_and_channel
    monkeypatch.setattr(bot, "get_channel", lambda cid: None)
    join(bot, fake_member(config))
    assert "Welcome not posted" in caplog.text
    assert str(NEW_MEMBER_ID) not in caplog.text  # no member details in the log


def test_discord_event_reaches_the_welcome_feature(bot_and_channel, config):
    """Going through bot.dispatch, the same way discord.py delivers a real join event."""
    bot, channel = bot_and_channel

    async def deliver():
        bot.loop = asyncio.get_running_loop()  # discord.py does this itself when logging in
        bot.dispatch("member_join", fake_member(config))
        await asyncio.sleep(0.05)  # give the scheduled listener a moment to run

    asyncio.run(deliver())
    assert len(channel.sent) == 1
