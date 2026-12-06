"""Word triggers: emoji reactions and short replies when a message contains a trigger word.

The triggers are listed in config.toml ([[triggers]] blocks), so adding one means adding a block
there, nothing else. On each message:
  - bots (including Fauna herself) are ignored;
  - triggers are checked in list order, and only the FIRST match fires, once per message;
  - matching ignores capitals and also matches inside longer words (it is meant for fun);
  - one response is picked at random from that trigger's reactions and messages;
  - text replies have a cooldown per channel ([cooldowns] trigger_text); reactions have none.
Fauna reads the message text to check it, but stores none of it.

Like the other features: plain, testable functions first, the small Discord part at the bottom.
"""

import logging
import random
from dataclasses import dataclass

import discord

from fauna.state import feature_enabled

log = logging.getLogger("fauna")

FEATURE = "triggers"
REACTION, MESSAGE = "reaction", "message"


# ---------------------------------------------------------------------------
# Part 1: plain functions
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Response:
    """One thing Fauna can do for a trigger: add a reaction, or post a message."""

    kind: str     # REACTION or MESSAGE
    content: str  # the emoji, or the message text


def find_trigger(text: str, triggers: list[dict]) -> dict | None:
    """Return the first trigger (in list order) with a word found in the text, or None.

    Capitals are ignored, and words also match inside longer words.
    """
    lowered = text.casefold()
    for trigger in triggers:
        if any(word.casefold() in lowered for word in trigger["words"]):
            return trigger
    return None


def responses_of(trigger: dict) -> list[Response]:
    """All the responses of a trigger: its reactions and its messages."""
    return ([Response(REACTION, emoji) for emoji in trigger["reactions"]]
            + [Response(MESSAGE, text) for text in trigger["messages"]])


def pick_response(trigger: dict, chooser=random.choice) -> Response:
    """Pick one response at random. Tests can pass their own `chooser` to make it predictable."""
    return chooser(responses_of(trigger))


class ChannelCooldown:
    """The per-channel cooldown for text replies, kept in memory only."""

    def __init__(self, seconds: float):
        self.seconds = seconds
        self._last_reply: dict[int, float] = {}

    def ready(self, channel_id: int, now: float) -> bool:
        """True if Fauna may post a text reply in this channel now."""
        last = self._last_reply.get(channel_id)
        return last is None or now - last >= self.seconds

    def record(self, channel_id: int, now: float) -> None:
        """Note that Fauna just replied in this channel."""
        self._last_reply[channel_id] = now


def decide(text: str, author_is_bot: bool, channel_id: int, now: float, triggers: list[dict],
           cooldown: ChannelCooldown, enabled: bool, chooser=random.choice):
    """Decide what to do with one message. Returns (trigger name, Response) or None.

    None means do nothing: a bot wrote it, triggers are switched off, nothing matched, or the
    picked response is a text reply and this channel is still cooling down.
    """
    if author_is_bot or not enabled:
        return None
    trigger = find_trigger(text, triggers)
    if trigger is None:
        return None
    response = pick_response(trigger, chooser)
    if response.kind == MESSAGE:
        if not cooldown.ready(channel_id, now):
            return None
        cooldown.record(channel_id, now)
    return trigger["name"], response


# ---------------------------------------------------------------------------
# Part 2: the Discord part
# ---------------------------------------------------------------------------

def setup(bot) -> None:
    """Listen to messages. Called once at start-up by bot.py."""
    cooldown = ChannelCooldown(bot.config["cooldowns"]["trigger_text"])
    triggers = bot.config.get("triggers", [])

    async def on_message(message: discord.Message):
        """Runs for every message Fauna can see."""
        if message.guild is None or message.guild.id != bot.config["discord"]["guild_id"]:
            return  # only our one server (and never direct messages)
        outcome = decide(message.content, message.author.bot, message.channel.id,
                         bot.clock_seconds(), triggers, cooldown,
                         feature_enabled(bot.state, FEATURE))
        if outcome is None:
            return
        name, response = outcome
        try:
            if response.kind == REACTION:
                await message.add_reaction(response.content)
            else:
                await message.channel.send(response.content)
        except discord.HTTPException as error:
            # For example, a server emoji from a server Fauna is not in. Logged, never a crash.
            log.error("Word trigger %r could not send %s %r: %s",
                      name, response.kind, response.content, error)

    bot.add_listener(on_message, "on_message")
