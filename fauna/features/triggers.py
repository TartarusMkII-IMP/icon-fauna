"""Word triggers: emoji reactions and short replies when a message contains a trigger word.

The triggers are listed in config.toml ([[triggers]] blocks), so adding one means adding a block
there, nothing else. On each message:
  - bots (including Fauna herself) are ignored;
  - EVERY matching trigger fires, once per message;
  - matching ignores capitals and also matches inside longer words (it is meant for fun);
  - each one picks one response at random from its own reactions and messages;
  - all the reactions picked are added, but at most ONE text reply is posted: the one from the
    trigger highest in the list;
  - text replies have a cooldown per channel ([cooldowns] trigger_text); reactions have none;
  - {user} in a text reply becomes a mention of the person who wrote the message, and that reply
    may ping only that one person (no @everyone, no roles, nobody else).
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


def find_triggers(text: str, triggers: list[dict]) -> list[dict]:
    """Return every trigger with a word found in the text, in list order (empty if none match).

    Capitals are ignored, and words also match inside longer words.
    """
    lowered = text.casefold()
    return [trigger for trigger in triggers
            if any(word.casefold() in lowered for word in trigger["words"])]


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


USER_PLACEHOLDER = "{user}"


def fill_reply(text: str, author_id: int) -> str:
    """Replace every {user} in a reply with a mention of the message's author.

    A reply without {user} comes back exactly as written. Plain text replacement (not Python's
    str.format) is used on purpose, so other curly brackets in a reply are left alone.
    """
    return text.replace(USER_PLACEHOLDER, f"<@{author_id}>")


def reply_mentions(text: str, author_id: int) -> discord.AllowedMentions:
    """Who a reply may ping: only the author if the reply used {user}, otherwise nobody.

    Even if the reply text contains @everyone, a role or another member's mention, Discord is told
    not to ping them.
    """
    if USER_PLACEHOLDER in text:
        return discord.AllowedMentions(everyone=False, roles=False,
                                       users=[discord.Object(id=author_id)], replied_user=False)
    return discord.AllowedMentions.none()


MAX_REACTIONS = 20  # the most different emoji Discord allows on one message


def decide(text: str, author_is_bot: bool, channel_id: int, now: float, triggers: list[dict],
           cooldown: ChannelCooldown, enabled: bool, chooser=random.choice) -> list[tuple[str, Response]]:
    """Decide what to do with one message. Returns a list of (trigger name, Response) to carry out.

    The reactions come first, in list order, then the text reply if there is one. Every matching
    trigger picks one response, and then:
      - the same emoji picked twice is added once, and there are never more than 20 reactions;
      - only the first text reply counts, and only if this channel is not cooling down.
    An empty list means do nothing: a bot wrote it, triggers are switched off, nothing matched, or
    the only response picked was a text reply during the cooldown.
    """
    if author_is_bot or not enabled:
        return []
    reactions, replies = [], []
    for trigger in find_triggers(text, triggers):
        response = pick_response(trigger, chooser)
        if response.kind == MESSAGE:
            replies.append((trigger["name"], response))
        elif response not in [picked for _, picked in reactions]:
            reactions.append((trigger["name"], response))

    to_do = reactions[:MAX_REACTIONS]
    if replies and cooldown.ready(channel_id, now):
        cooldown.record(channel_id, now)
        to_do.append(replies[0])  # the trigger highest in the list wins
    return to_do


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
        to_do = decide(message.content, message.author.bot, message.channel.id,
                       bot.clock_seconds(), triggers, cooldown,
                       feature_enabled(bot.state, FEATURE))
        for name, response in to_do:
            try:
                if response.kind == REACTION:
                    await message.add_reaction(response.content)
                else:
                    await message.channel.send(
                        fill_reply(response.content, message.author.id),
                        allowed_mentions=reply_mentions(response.content, message.author.id))
            except discord.HTTPException as error:
                # For example, a server emoji from a server Fauna is not in. Logged, never a crash,
                # and the other responses still go ahead.
                log.error("Word trigger %r could not send %s %r: %s",
                          name, response.kind, response.content, error)

    bot.add_listener(on_message, "on_message")
