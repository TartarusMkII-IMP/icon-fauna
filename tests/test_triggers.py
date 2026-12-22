"""Tests for the word triggers, with a fake clock and fake Discord messages."""

import asyncio
import re
import tomllib
from pathlib import Path
from types import SimpleNamespace

import discord
import pytest

from tests.conftest import FIXTURES
from fauna.bot import FaunaBot
from fauna.config import ConfigError, load_config
from fauna.features.triggers import (
    MESSAGE, REACTION, ChannelCooldown, Response, decide, fill_reply, find_triggers,
    reply_mentions, responses_of,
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


def names(text):
    """The names of the triggers that match a text."""
    return [trigger["name"] for trigger in find_triggers(text, TRIGGERS)]


# --- Matching ----------------------------------------------------------------

def test_matching_ignores_capitals():
    assert names("FAUNA, are you there?") == ["fauna"]


def test_matching_also_inside_longer_words():
    assert names("the insitors are coming") == ["insitor"]


def test_phrases_match_too():
    assert names("Good Morning everyone") == ["hello"]


def test_no_match():
    assert names("nothing to see here") == []


def test_every_matching_trigger_is_found_in_list_order():
    """The order comes from the list, not from the message."""
    assert names("hello Insitor and Fauna") == ["fauna", "insitor", "hello"]


def test_a_trigger_matches_once_even_if_several_of_its_words_are_there():
    assert names("hello and good morning, hello") == ["hello"]


# --- Deciding ----------------------------------------------------------------

def test_bots_are_ignored():
    cooldown = ChannelCooldown(15)
    assert decide("fauna", True, 1, 0, TRIGGERS, cooldown, True) == []


def test_switched_off_does_nothing():
    assert decide("fauna", False, 1, 0, TRIGGERS, ChannelCooldown(15), False) == []


def test_random_choice_from_the_list():
    seen = set()
    for _ in range(200):
        [(name, response)] = decide("hello", False, 1, 0, TRIGGERS, ChannelCooldown(0), True)
        seen.add(response.content)
    assert seen == {"Good morning.", "Greetings."}  # both get picked over many tries


def test_reactions_have_no_cooldown():
    cooldown = ChannelCooldown(15)
    for now in (0, 1, 2):
        assert decide("fauna", False, 1, now, TRIGGERS, cooldown, True) == [
            ("fauna", Response(REACTION, "👀"))]


def test_text_replies_have_a_per_channel_cooldown():
    cooldown = ChannelCooldown(15)
    assert decide("hello", False, 1, 100, TRIGGERS, cooldown, True, first) != []
    assert decide("hello", False, 1, 110, TRIGGERS, cooldown, True, first) == []   # too soon
    assert decide("hello", False, 2, 110, TRIGGERS, cooldown, True, first) != []  # other channel
    assert decide("fauna", False, 1, 110, TRIGGERS, cooldown, True) != []  # reactions still work
    assert decide("hello", False, 1, 115, TRIGGERS, cooldown, True, first) != []  # 15 s later


def trigger(name, reactions=(), messages=()):
    """A test trigger that matches the word "go"."""
    return {"name": name, "words": ["go"], "reactions": list(reactions), "messages": list(messages)}


def outcome(triggers, cooldown=None, now=0):
    """What Fauna does for the message "go", as (trigger name, emoji or text) pairs."""
    to_do = decide("go", False, 1, now, triggers, cooldown or ChannelCooldown(15), True, first)
    return [(name, response.content) for name, response in to_do]


def test_two_reactions_both_happen():
    assert outcome([trigger("a", ["👀"]), trigger("b", ["✅"])]) == [("a", "👀"), ("b", "✅")]


def test_a_reaction_and_a_reply_both_happen():
    assert outcome([trigger("a", [], ["Hi."]), trigger("b", ["✅"])]) == [("b", "✅"), ("a", "Hi.")]


def test_only_the_highest_reply_is_posted():
    triggers = [trigger("a", ["👀"]), trigger("b", [], ["First."]), trigger("c", [], ["Second."])]
    assert outcome(triggers) == [("a", "👀"), ("b", "First.")]


def test_cooldown_blocks_the_reply_but_not_the_reactions():
    triggers, cooldown = [trigger("a", ["👀"]), trigger("b", [], ["Hi."])], ChannelCooldown(15)
    assert outcome(triggers, cooldown, now=0) == [("a", "👀"), ("b", "Hi.")]
    assert outcome(triggers, cooldown, now=10) == [("a", "👀")]
    assert outcome(triggers, cooldown, now=15) == [("a", "👀"), ("b", "Hi.")]


def test_the_same_emoji_is_added_once():
    assert outcome([trigger("a", ["👀"]), trigger("b", ["👀"])]) == [("a", "👀")]


def test_never_more_than_20_reactions_but_the_reply_still_goes():
    many = [trigger(str(n), [f"<:e:{n}>"]) for n in range(25)] + [trigger("talk", [], ["Hi."])]
    to_do = outcome(many)
    assert len(to_do) == 21
    assert to_do[-1] == ("talk", "Hi.")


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


# --- The triggers guide ----------------------------------------------------------

GUIDE = Path(__file__).resolve().parent.parent / "docs" / "TRIGGERS_GUIDE.md"


def guide_examples() -> list[str]:
    """Every ```toml example in docs/TRIGGERS_GUIDE.md."""
    return re.findall(r"```toml\n(.*?)```", GUIDE.read_text(encoding="utf-8"), re.DOTALL)


def test_the_guide_has_examples():
    assert len(guide_examples()) >= 4


@pytest.mark.parametrize("example", guide_examples())
def test_every_guide_example_is_valid_toml(example):
    """Each example must be correct TOML (the format of config.toml), even the one-line ones.

    The guide's examples are indented inside lists, so their indentation is removed first.
    """
    tomllib.loads("\n".join(line.strip() for line in example.splitlines()))


def test_guide_trigger_blocks_pass_the_config_check(example_config_path):
    """The full [[triggers]] examples in the guide, added to the template, load and pass the check."""
    blocks = [e for e in guide_examples() if "[[triggers]]" in e]
    assert len(blocks) >= 2
    with open(example_config_path, "a", encoding="utf-8") as file:
        for block in blocks:
            file.write("\n" + block)
    config = load_config(example_config_path)
    assert len(config["triggers"]) == 2 + len(blocks)


def test_guide_one_line_examples_fit_into_a_trigger(example_config_path):
    """Lines like `messages = [...]` from the guide, put into a trigger block, pass the check."""
    lines = [e.strip() for e in guide_examples() if e.strip().startswith("messages")]
    assert lines
    with open(example_config_path, "a", encoding="utf-8") as file:
        for number, line in enumerate(lines):
            file.write(f'\n[[triggers]]\nname = "guide {number}"\nwords = ["w{number}"]\n'
                       f'reactions = []\n{line}\n')
    load_config(example_config_path)


# --- {user} in replies ------------------------------------------------------------

def test_user_becomes_the_author_mention():
    assert fill_reply("Acknowledged, {user}.", 42) == "Acknowledged, <@42>."


def test_user_twice_is_replaced_twice():
    assert fill_reply("{user}? Yes, {user}.", 42) == "<@42>? Yes, <@42>."


def test_reply_without_user_is_unchanged():
    assert fill_reply("I am listening. {not a placeholder} @everyone", 42) == (
        "I am listening. {not a placeholder} @everyone")


def test_user_reply_may_ping_only_the_author():
    allowed = reply_mentions("Hello {user}, and @everyone", 42)
    assert allowed.everyone is False
    assert allowed.roles is False
    assert allowed.replied_user is False
    assert [user.id for user in allowed.users] == [42]


def test_other_replies_ping_nobody():
    allowed = reply_mentions("Hello @everyone <@7>", 42)
    assert allowed.everyone is False and allowed.roles is False and allowed.users is False


# --- Through the bot, with fake messages ---------------------------------------

class FakeMessage:
    def __init__(self, text, guild_id, is_bot=False, channel_id=10, fail_reaction=False):
        self.content = text
        self.guild = SimpleNamespace(id=guild_id)
        self.author = SimpleNamespace(bot=is_bot, id=4242)
        self.reactions, self.replies, self.mentions = [], [], []
        self.fail_reaction = fail_reaction
        outer = self

        class Channel:
            id = channel_id

            async def send(self, text, allowed_mentions=None):
                outer.replies.append(text)
                outer.mentions.append(allowed_mentions)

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


def test_message_with_both_words_gets_both_reactions(bot):
    message = FakeMessage("Fauna, for the Insitor", bot.config["discord"]["guild_id"])
    deliver(bot, message)
    assert message.reactions == ["👀", "<:ICLOGO:1526856504924307567>"]


def test_a_failed_reaction_does_not_stop_the_reply(bot, caplog):
    bot.config["triggers"][1]["reactions"] = []
    bot.config["triggers"][1]["messages"] = ["For the network."]
    message = FakeMessage("fauna insitor", bot.config["discord"]["guild_id"], fail_reaction=True)
    deliver(bot, message)
    assert "'fauna'" in caplog.text
    assert message.replies == ["For the network."]


def test_reply_through_the_bot_fills_user_and_pings_only_the_author(bot):
    bot.config["triggers"][0]["reactions"] = []
    bot.config["triggers"][0]["messages"] = ["Acknowledged, {user}. @everyone"]
    # setup() read the trigger list when the bot was made; it is the same list, so the change shows.
    message = FakeMessage("fauna?", bot.config["discord"]["guild_id"])
    deliver(bot, message)
    assert message.replies == ["Acknowledged, <@4242>. @everyone"]
    allowed = message.mentions[0]
    assert allowed.everyone is False and [user.id for user in allowed.users] == [4242]


def test_plain_reply_through_the_bot_pings_nobody(bot):
    bot.config["triggers"][0]["reactions"] = []
    bot.config["triggers"][0]["messages"] = ["I am listening."]
    message = FakeMessage("fauna?", bot.config["discord"]["guild_id"])
    deliver(bot, message)
    assert message.replies == ["I am listening."]
    assert message.mentions[0].users is False and message.mentions[0].everyone is False
