"""Tests for the word triggers, with a fake clock and fake Discord messages."""

import asyncio
from types import SimpleNamespace

import discord
import pytest

from tests.conftest import FIXTURES
from fauna.bot import FaunaBot
from fauna.config import ConfigError, load_config
from fauna.features.triggers import (
    MESSAGE, REACTION, ChannelCooldown, Response, decide, find_trigger, responses_of,
)
from fauna.names import load_materials
from fauna.state import DEFAULT_STATE

TRIGGERS = [
    {"name": "fauna", "words": ["fauna"], "reactions": ["👀"], "messages": []},
    {"name": "insitor", "words": ["insitor"], "reactions": ["<:ICLOGO:1526856504924307567>"],
     "messages": []},
    {"name": "hello", "words": ["good morning", "hello"], "reactions": [],
     "messages": ["Good morning.", "Greetings."]},
]


def first(options):
    """A predictable stand-in for random.choice: always the first option."""
    return options[0]


# --- Matching ----------------------------------------------------------------

def test_matching_ignores_capitals():
    assert find_trigger("FAUNA, are you there?", TRIGGERS)["name"] == "fauna"


def test_matching_also_inside_longer_words():
    assert find_trigger("the insitors are coming", TRIGGERS)["name"] == "insitor"


def test_phrases_match_too():
    assert find_trigger("Good Morning everyone", TRIGGERS)["name"] == "hello"


def test_no_match():
    assert find_trigger("nothing to see here", TRIGGERS) is None


def test_only_the_first_trigger_in_the_list_fires():
    """'Insitor' comes after 'Fauna' in the list, so a message with both fires only 'fauna'."""
    assert find_trigger("Insitor and Fauna", TRIGGERS)["name"] == "fauna"


# --- Deciding ----------------------------------------------------------------

def test_bots_are_ignored():
    cooldown = ChannelCooldown(15)
    assert decide("fauna", True, 1, 0, TRIGGERS, cooldown, True) is None


def test_switched_off_does_nothing():
    assert decide("fauna", False, 1, 0, TRIGGERS, ChannelCooldown(15), False) is None


def test_random_choice_from_the_list():
    seen = set()
    for _ in range(200):
        name, response = decide("hello", False, 1, 0, TRIGGERS, ChannelCooldown(0), True)
        seen.add(response.content)
    assert seen == {"Good morning.", "Greetings."}  # both get picked over many tries


def test_reactions_have_no_cooldown():
    cooldown = ChannelCooldown(15)
    for now in (0, 1, 2):
        assert decide("fauna", False, 1, now, TRIGGERS, cooldown, True) == (
            "fauna", Response(REACTION, "👀"))


def test_text_replies_have_a_per_channel_cooldown():
    cooldown = ChannelCooldown(15)
    assert decide("hello", False, 1, 100, TRIGGERS, cooldown, True, first) is not None
    assert decide("hello", False, 1, 110, TRIGGERS, cooldown, True, first) is None   # too soon
    assert decide("hello", False, 2, 110, TRIGGERS, cooldown, True, first) is not None  # other channel
    assert decide("fauna", False, 1, 110, TRIGGERS, cooldown, True) is not None  # reactions still work
    assert decide("hello", False, 1, 115, TRIGGERS, cooldown, True, first) is not None  # 15 s later


def test_responses_include_reactions_and_messages():
    trigger = {"name": "x", "words": ["x"], "reactions": ["👀"], "messages": ["Hi."]}
    assert responses_of(trigger) == [Response(REACTION, "👀"), Response(MESSAGE, "Hi.")]


# --- Config checks -------------------------------------------------------------

def test_example_triggers_load(example_config_path):
    config = load_config(example_config_path)
    assert [t["name"] for t in config["triggers"]] == ["fauna", "insitor"]


@pytest.mark.parametrize("block, message", [
    ('[[triggers]]\nname = "x"\nwords = []\nreactions = ["👀"]\nmessages = []\n', "at least one word"),
    ('[[triggers]]\nname = "x"\nwords = ["x"]\nreactions = []\nmessages = []\n', "reaction or message"),
    ('[[triggers]]\nname = "x"\nwords = "x"\nreactions = ["👀"]\nmessages = []\n', "words should be a list"),
])
def test_bad_triggers_are_explained(example_config_path, block, message):
    with open(example_config_path, "a", encoding="utf-8") as file:
        file.write("\n" + block)
    with pytest.raises(ConfigError, match=message):
        load_config(example_config_path)


# --- Through the bot, with fake messages ---------------------------------------

class FakeMessage:
    def __init__(self, text, guild_id, is_bot=False, channel_id=10, fail_reaction=False):
        self.content = text
        self.guild = SimpleNamespace(id=guild_id)
        self.author = SimpleNamespace(bot=is_bot)
        self.reactions, self.replies = [], []
        self.fail_reaction = fail_reaction
        outer = self

        class Channel:
            id = channel_id

            async def send(self, text):
                outer.replies.append(text)

        self.channel = Channel()

    async def add_reaction(self, emoji):
        if self.fail_reaction:
            response = SimpleNamespace(status=400, reason="Bad Request")
            raise discord.HTTPException(response, {"code": 10014, "message": "Unknown Emoji"})
        self.reactions.append(emoji)


@pytest.fixture
def bot(example_config_path, tmp_path):
    config = load_config(example_config_path)
    state = {**DEFAULT_STATE, "features": {}, "alerts": {}}
    return FaunaBot(config, load_materials(FIXTURES / "sample_materials.csv"), None, state,
                    {"prices": tmp_path / "p.json", "state": tmp_path / "s.json"})


def deliver(bot, message):
    for listener in bot.extra_events["on_message"]:
        asyncio.run(listener(message))


def test_fauna_gets_eyes(bot):
    message = FakeMessage("Hi Fauna!", bot.config["discord"]["guild_id"])
    deliver(bot, message)
    assert message.reactions == ["👀"]


def test_insitor_gets_the_icon_emoji(bot):
    message = FakeMessage("for the Insitor", bot.config["discord"]["guild_id"])
    deliver(bot, message)
    assert message.reactions == ["<:ICLOGO:1526856504924307567>"]


def test_bot_messages_ignored(bot):
    message = FakeMessage("fauna", bot.config["discord"]["guild_id"], is_bot=True)
    deliver(bot, message)
    assert message.reactions == []


def test_other_servers_ignored(bot):
    message = FakeMessage("fauna", 999)
    deliver(bot, message)
    assert message.reactions == []


def test_failed_emoji_is_logged_with_details_and_does_not_crash(bot, caplog):
    message = FakeMessage("insitor", bot.config["discord"]["guild_id"], fail_reaction=True)
    deliver(bot, message)
    assert "'insitor'" in caplog.text                 # the trigger name
    assert "1526856504924307567" in caplog.text       # the emoji ID
    assert "Unknown Emoji" in caplog.text             # Discord's error text
    assert "for the" not in caplog.text               # never the message content
