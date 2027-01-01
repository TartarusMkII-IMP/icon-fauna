"""MAT emoji reactions: when a message names a MAT (an item), Fauna reacts with that MAT's emoji.

The MATs and their emojis are listed in data/mat_emojis.csv, which Tartarus edits by hand. One row per
MAT: its triggers (the ticker and any common names, separated by semicolons) and its emoji. On each
message:
  - bots (including Fauna herself) are ignored;
  - a trigger has to stand on its own: "500rat" and "RAT.IC1" count, "great" and "rats" do not;
  - at most 5 emojis are added, in the order the MATs appear in the message, each one once.
This is separate from the word triggers in config.toml, which can react to the same message.
Fauna reads the message text to check it, but stores none of it.

This file has three parts:
  1. Plain functions that decide things (no Discord inside, so they can be tested offline).
  2. Reading data/mat_emojis.csv.
  3. The small Discord part.
"""

import csv
import logging
import re
from dataclasses import dataclass
from pathlib import Path

import discord

from fauna.state import feature_enabled

log = logging.getLogger("fauna")

FEATURE = "ticker-emojis"  # the name of its on/off switch
MAX_REACTIONS = 5      # the most MAT emojis on one message

COLUMNS = ["triggers", "emoji"]  # the header row of mat_emojis.csv

# A server emoji, such as <:rat:123456789012345678>. An animated one starts with <a: instead.
SERVER_EMOJI = re.compile(r"<a?:[A-Za-z0-9_]{2,32}:[0-9]{17,20}>")


# ---------------------------------------------------------------------------
# Part 1: plain functions
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class MatEmoji:
    """One usable row of the list."""

    pattern: re.Pattern  # finds any of its triggers in a message
    emoji: str


def make_pattern(triggers: list[str]) -> re.Pattern:
    """Build the search pattern for one MAT's triggers. Capitals are ignored.

    There may be no letter directly before a trigger, and no letter or number directly after it.
    Python's usual word boundary is not used, because it would miss "500rat" and "_rat_" (which is
    how Discord writes italics).
    """
    either = "|".join(re.escape(trigger) for trigger in triggers)
    # [^\W\d_] means "a letter" and [^\W_] means "a letter or a number".
    return re.compile(rf"(?<![^\W\d_])(?:{either})(?![^\W_])", re.IGNORECASE)


def find_emojis(text: str, mats: list[MatEmoji]) -> list[str]:
    """The emojis to add to a message: in the order the MATs appear in it, each once, at most 5."""
    found = [(match.start(), mat.emoji) for mat in mats if (match := mat.pattern.search(text))]
    found.sort(key=lambda item: item[0])
    return list(dict.fromkeys(emoji for _, emoji in found))[:MAX_REACTIONS]


def is_emoji(text: str) -> bool:
    """True if this looks like an emoji: a server emoji, or a normal one such as 🌾.

    A normal one is recognised loosely: it holds a special character, and no plain letters or spaces.
    """
    if SERVER_EMOJI.fullmatch(text):
        return True
    return not text.isascii() and not re.search(r"[A-Za-z<>:\s]", text)


# ---------------------------------------------------------------------------
# Part 2: data/mat_emojis.csv
# ---------------------------------------------------------------------------

def read_row(line: str) -> tuple[list[str], str]:
    """Split one line of the file into its triggers and its emoji.

    Raises ValueError with the reason if the line cannot be used.
    """
    cells = [cell.strip() for cell in next(csv.reader([line], strict=True))]
    if len(cells) < 2:
        raise ValueError("it has no comma between the triggers and the emoji")
    if any(cells[2:]):
        raise ValueError("it has too many commas (separate triggers with semicolons)")
    triggers = [trigger.strip() for trigger in cells[0].split(";") if trigger.strip()]
    if not triggers:
        raise ValueError("it has no triggers")
    if cells[1] and not is_emoji(cells[1]):
        raise ValueError(f"{cells[1]!r} is not an emoji (a server emoji looks like <:name:ID>)")
    return triggers, cells[1]


def load_mat_emojis(path: Path) -> tuple[list[MatEmoji], int]:
    """Read mat_emojis.csv. Returns the usable rows, and how many rows still wait for an emoji.

    This list is an extra, so a mistake in it never stops Fauna. A row she cannot read is skipped and
    noted in the error log. If the whole file cannot be used, that is noted and the list is empty.
    """
    try:
        # "utf-8-sig" also copes with the invisible marker some spreadsheet programs add at the start.
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeDecodeError) as error:
        log.error("The MAT emoji list could not be read, so there are no MAT reactions: %s", error)
        return [], 0
    header = [cell.strip().lower() for cell in lines[0].split(",")] if lines else []
    if header[:2] != COLUMNS:
        log.error("The MAT emoji list was not used: the first line of %s should be %s",
                  path.name, ",".join(COLUMNS))
        return [], 0

    mats, waiting = [], 0
    # Each line is read on its own, so a mistake in one can never spoil the next.
    for number, line in enumerate(lines[1:], start=2):
        if not line.strip(" ,"):
            continue  # an empty line
        try:
            triggers, emoji = read_row(line)
        except (ValueError, csv.Error) as error:
            log.error("Line %s of %s was skipped: %s", number, path.name, error)
            continue
        if emoji:
            mats.append(MatEmoji(make_pattern(triggers), emoji))
        else:
            waiting += 1
    return mats, waiting


# ---------------------------------------------------------------------------
# Part 3: the Discord part
# ---------------------------------------------------------------------------

def setup(bot) -> None:
    """Listen to messages. Called once at start-up by bot.py."""

    async def on_message(message: discord.Message):
        """Runs for every message Fauna can see."""
        if message.guild is None or message.guild.id != bot.config["discord"]["guild_id"]:
            return  # only our one server (and never direct messages)
        if message.author.bot or not feature_enabled(bot.state, FEATURE):
            return
        for emoji in find_emojis(message.content, bot.mat_emojis):
            try:
                await message.add_reaction(emoji)
            except discord.HTTPException as error:
                # For example, an emoji from a server Fauna is not in. The others still go ahead.
                log.error("Could not add the MAT emoji %s: %s", emoji, error)

    bot.add_listener(on_message, "on_message")
