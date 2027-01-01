"""The Archive: ready-made replies that moderators save, and that anyone can have Fauna post.

- /arch [name]: post a saved response in the channel, for everyone to see (cooldown per person).
- /archlist: list the names of all responses. Only the person who asked sees it.
- /archadd, /archedit [name], /archremove [name]: moderators, and members with the optional Archive
  editor role (server.toml: roles.archive_editor). The first two open a form.

The responses are kept in data/archive.json: each one's name and text, who submitted it, and who last
edited it, and when. /arch shows that in small text under the response. This is separate from the word triggers.

This file has three parts:
  1. Plain functions that decide things (no Discord inside, so they can be tested offline).
  2. Reading and writing data/archive.json.
  3. The Discord part: the form and the five commands.
"""

import json
import logging
import os
from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import Path

import discord
from discord import app_commands

from fauna.features.admin import is_moderator
from fauna.features.mat import MAX_SUGGESTIONS, Cooldown
from fauna.prices import parse_timestamp
from fauna.state import feature_enabled

log = logging.getLogger("fauna")

FEATURE = "archive"  # the name of its on/off switch; only the slash commands say "arch", to be short

MAX_NAME = 50        # characters in a name
MAX_TEXT = 2000      # characters in a text: the most a normal Discord message holds
FORM_SECONDS = 24 * 3600  # an open form is forgotten after a day, so abandoned ones do not pile up


# ---------------------------------------------------------------------------
# Part 1: plain functions
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Signer:
    """Someone who submitted or edited a response."""

    id: int    # their Discord ID, to find the name they use now
    name: str  # their server name at that moment, for when they have left
    when: datetime | None = None  # None: saved before Fauna kept the date


@dataclass(frozen=True)
class Response:
    """One saved response."""

    name: str  # as the moderator typed it
    text: str
    submitted_by: Signer | None = None  # None: saved before Fauna kept track of this
    edited_by: Signer | None = None     # None: never edited since then


class ArchiveProblem(Exception):
    """A change that is refused. `reason` is the name of the phrase to answer with."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason  # "blank", "name_taken" or "unknown"


def can_edit_archive(role_ids, roles: dict) -> bool:
    """True if someone may change the Archive: a moderator or an Archive editor.

    roles: the [roles] section of server.toml. Without an archive_editor there, only moderators may.
    """
    return is_moderator(role_ids, roles["moderator"]) or roles.get("archive_editor") in set(role_ids)


def name_key(name: str) -> str:
    """How a name is looked up: without spaces at the ends, and ignoring capitals."""
    return name.strip().casefold()


def with_response(responses: dict, name: str, text: str, person: Signer | None = None,
                  replacing: str | None = None) -> dict:
    """Return a copy of the Archive with one response added or changed.

    responses: the Archive, a lookup table from name_key(name) to Response
    person: who is adding or changing it. Who submitted it first never changes.
    replacing: the current name of the response being edited, or None when adding a new one

    The original is left alone, so nothing changes in use until the copy is safely on disk.
    Raises ArchiveProblem if the change is not allowed.
    """
    name, text = name.strip(), text.strip()
    changed = dict(responses)
    old = None if replacing is None else changed.pop(name_key(replacing), None)
    if replacing is not None and old is None:
        raise ArchiveProblem("unknown")  # someone removed it while the form was open
    if not name or not text:
        raise ArchiveProblem("blank")
    if name_key(name) in changed:
        raise ArchiveProblem("name_taken")
    changed[name_key(name)] = (
        Response(name, text, submitted_by=person) if old is None
        else Response(name, text, submitted_by=old.submitted_by, edited_by=person))
    return changed


def without_response(responses: dict, name: str) -> dict:
    """Return a copy of the Archive with one response removed."""
    changed = dict(responses)
    if changed.pop(name_key(name), None) is None:
        raise ArchiveProblem("unknown")
    return changed


def sorted_names(responses: dict) -> list[str]:
    """All names in alphabetical order, ignoring capitals."""
    return [responses[key].name for key in sorted(responses)]


def suggest_names(text: str, responses: dict) -> list[str]:
    """Up to 25 names matching what someone has typed so far. Capitals are ignored.

    Order: the exact match, names that start with the text, names that contain it, alphabetical
    within each group. An empty box gives the first 25 names, since people do not know them.
    """
    typed = name_key(text)

    def group(key: str) -> int:
        """0 for an exact match, 1 for "starts with", 2 for "contains"."""
        return 0 if key == typed else 1 if key.startswith(typed) else 2

    found = sorted((key for key in responses if typed in key), key=lambda key: (group(key), key))
    return [responses[key].name for key in found[:MAX_SUGGESTIONS]]


def signature(response: Response, current_name, phrases: dict) -> str:
    """The small line under a response, e.g. "-# Submitted by Ana, <date> · Last edited by Ben, <date>".

    current_name: a function that gives the server name someone uses now, or None if they have left

    Each date is a code such as <t:1798804800:D>. Discord shows it as a date in the reader's own time
    zone and language. Someone saved without a date gets only their name.

    Returns "" if nobody is known. The names are plain text: their formatting characters are
    escaped, and nothing in them can turn into a mention.
    """
    parts = []
    for key in ("submitted_by", "edited_by"):
        person = getattr(response, key)
        if person:
            name = discord.utils.escape_markdown(current_name(person.id) or person.name)
            part = phrases[key].format(name=discord.utils.escape_mentions(name))
            if person.when:
                part += f", {discord.utils.format_dt(person.when, 'D')}"  # D = a date without a time
            parts.append(part)
    return "-# " + " · ".join(parts) if parts else ""  # Discord shows a "-# " line in small text


def signed_messages(text: str, small_line: str) -> list[str]:
    """A response with its names underneath: one message, or two if they do not fit in one."""
    if not small_line:
        return [text]
    together = f"{text}\n{small_line}"
    return [together] if len(together) <= MAX_TEXT else [text, small_line]


def list_messages(responses: dict, phrases: dict) -> list[str]:
    """The /archlist reply: one name per line, in as many messages as it takes.

    Formatting characters such as * are escaped, so each name shows exactly as it was typed.
    """
    if not responses:
        return [phrases["list_empty"]]
    messages = [phrases["list_header"]]
    for name in sorted_names(responses):
        line = discord.utils.escape_markdown(name)
        if len(messages[-1]) + 1 + len(line) > MAX_TEXT:
            messages.append(line)
        else:
            messages[-1] += "\n" + line
    return messages


# ---------------------------------------------------------------------------
# Part 2: data/archive.json
# ---------------------------------------------------------------------------

class ArchiveFileError(Exception):
    """Raised when archive.json exists but cannot be used. The message is meant for people."""


def read_signer(item: dict, key: str, number: int) -> Signer | None:
    """Read who submitted or edited a response. None if the file does not say (an older response)."""
    if key not in item:
        return None
    saved = item[key]
    if not isinstance(saved, dict) or type(saved.get("id")) is not int \
            or not isinstance(saved.get("name"), str):
        raise ValueError(f'"{key}" of response {number} does not have an id and a name')
    if "when" not in saved:
        return Signer(saved["id"], saved["name"])
    try:
        when = parse_timestamp(saved["when"])
    except (AttributeError, TypeError, ValueError):  # not text, or not a date
        when = None
    if when is None or when.tzinfo is None:  # without a time zone it could mean another day
        raise ValueError(f'"{key}" of response {number} has a date that cannot be read')
    return Signer(saved["id"], saved["name"], when)


def signer_to_save(person: Signer) -> dict:
    """How someone is written in the file: the opposite of read_signer. A missing date is skipped."""
    saved = {"id": person.id, "name": person.name}
    if person.when:
        saved["when"] = person.when.isoformat()
    return saved


def load_archive(path: Path) -> dict[str, Response]:
    """Read archive.json. No file yet means an empty Archive.

    A damaged file raises ArchiveFileError, and Fauna then refuses to start. Starting with an
    empty Archive instead would overwrite the moderators' work at the next change.
    """
    if not path.exists():
        return {}
    try:
        with open(path, encoding="utf-8") as file:
            saved = json.load(file)
        if not isinstance(saved, list):
            raise ValueError("it does not hold a list of responses")
        responses = {}
        for number, item in enumerate(saved, start=1):
            if not isinstance(item, dict) or not all(
                    isinstance(item.get(key), str) for key in ("name", "text")):
                raise ValueError(f"response {number} does not have a name and a text")
            try:
                responses = with_response(responses, item["name"], item["text"])
                key = name_key(item["name"])
                responses[key] = replace(responses[key],
                                         submitted_by=read_signer(item, "submitted_by", number),
                                         edited_by=read_signer(item, "edited_by", number))
            except ArchiveProblem as problem:
                raise ValueError({
                    "blank": f"response {number} has an empty name or text",
                    "name_taken": f"response {number} has the same name as an earlier one",
                }[problem.reason]) from None
    except (OSError, ValueError) as error:
        raise ArchiveFileError(
            f"The file with the saved responses (the Archive) could not be read:\n  {path}\n"
            f"What is wrong: {error}\n\n"
            "Fauna has not changed the file, because the moderators' responses are in it.\n"
            "Repair it, or put back a copy that worked. To start with an empty Archive instead,\n"
            "move the file to another folder."
        ) from None
    return responses


def save_archive(path: Path, responses: dict) -> None:
    """Write archive.json safely: a temporary file first, then swapped in with one step.

    That way a crash in the middle never leaves a half-written file behind.
    """
    saved = []
    for item in responses.values():
        entry = {"name": item.name, "text": item.text}
        for key in ("submitted_by", "edited_by"):
            person = getattr(item, key)
            if person:  # someone who is not known is left out of the file
                entry[key] = signer_to_save(person)
        saved.append(entry)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_name(path.name + ".tmp")
    with open(temp_path, "w", encoding="utf-8") as file:
        json.dump(saved, file, indent=2)
    os.replace(temp_path, path)


# ---------------------------------------------------------------------------
# Part 3: the Discord part
# ---------------------------------------------------------------------------

def store(bot, responses: dict) -> bool:
    """Save a changed Archive and start using it. Returns False, keeping the old one, if that fails."""
    try:
        save_archive(bot.paths["archive"], responses)
    except OSError as error:
        log.error("Could not save the Archive: %s", error)
        return False
    bot.archive = responses
    return True


async def refuse_if_not_editor(bot, interaction: discord.Interaction) -> bool:
    """Send the refusal and return True if the person may not change the Archive."""
    role_ids = [role.id for role in getattr(interaction.user, "roles", [])]
    if can_edit_archive(role_ids, bot.config["roles"]):
        return False
    await interaction.response.send_message(
        bot.config["phrases"]["arch"]["refused"], ephemeral=True)
    return True


class ResponseForm(discord.ui.Modal):
    """The form behind /archadd and /archedit: a box for the name and a box for the text."""

    def __init__(self, bot, existing: Response | None = None):
        """`existing` is the response being edited, or None to add a new one."""
        phrases = bot.config["phrases"]["arch"]
        super().__init__(title=phrases["edit_title" if existing else "add_title"],
                         timeout=FORM_SECONDS)
        self.bot = bot
        self.existing = existing
        self.name_box = discord.ui.TextInput(
            max_length=MAX_NAME, default=existing.name if existing else None)
        self.text_box = discord.ui.TextInput(
            style=discord.TextStyle.paragraph, max_length=MAX_TEXT,
            default=existing.text if existing else None)
        self.add_item(discord.ui.Label(text=phrases["name_label"], component=self.name_box))
        self.add_item(discord.ui.Label(text=phrases["text_label"], component=self.text_box))

    async def on_submit(self, interaction: discord.Interaction) -> None:
        """Runs when someone sends the form: save it, or say why not and return the text."""
        phrases = self.bot.config["phrases"]["arch"]
        name, text = self.name_box.value.strip(), self.text_box.value.strip()

        # The role is checked again: it may have been taken away while the form was open.
        if not await refuse_if_not_editor(self.bot, interaction):
            try:
                person = Signer(interaction.user.id, interaction.user.display_name,
                                self.bot.now_utc().replace(microsecond=0))
                changed = with_response(self.bot.archive, name, text, person,
                                        replacing=self.existing.name if self.existing else None)
                reason = None if store(self.bot, changed) else "not_saved"
            except ArchiveProblem as problem:
                reason = problem.reason
            if reason is None:
                done = phrases["edited" if self.existing else "added"]
                await interaction.response.send_message(
                    done.format(name=discord.utils.escape_markdown(name)), ephemeral=True)
                return
            await interaction.response.send_message(phrases[reason], ephemeral=True)

        # Not saved: give the text back so it can be copied. It gets its own message, because the
        # reason and a full 2,000-character text do not fit in one.
        if text:
            await interaction.followup.send(text, ephemeral=True)


def setup(bot) -> None:
    """Register the five Archive commands. Called once at start-up by bot.py."""
    phrases = bot.config["phrases"]["arch"]
    cooldown = Cooldown(bot.config["cooldowns"]["arch"])

    async def refuse_if_off(interaction: discord.Interaction) -> bool:
        """Say so and return True if the Archive is switched off."""
        if feature_enabled(bot.state, FEATURE):
            return False
        await interaction.response.send_message(
            bot.config["phrases"]["common"]["disabled"], ephemeral=True)
        return True

    async def name_suggestions(interaction: discord.Interaction, current: str):
        """Runs as someone types in a name box. Gives nothing while the Archive is off."""
        if not feature_enabled(bot.state, FEATURE):
            return []
        return [app_commands.Choice(name=name, value=name)
                for name in suggest_names(current, bot.archive)]

    @app_commands.command(name="arch", description=phrases["description"])
    @app_commands.describe(name=phrases["name_description"])
    @app_commands.autocomplete(name=name_suggestions)
    async def arch(interaction: discord.Interaction, name: str):
        """Post a saved response for everyone to see."""
        if await refuse_if_off(interaction):
            return
        now = bot.clock_seconds()
        wait = cooldown.seconds_left(interaction.user.id, now)
        if wait:
            await interaction.response.send_message(
                phrases["cooldown"].format(seconds=wait), ephemeral=True)
            return
        cooldown.record_use(interaction.user.id, now)
        response = bot.archive.get(name_key(name))
        if response is None:
            await interaction.response.send_message(phrases["unknown"], ephemeral=True)
            return

        def current_name(user_id: int) -> str | None:
            """The name someone uses in the server now, or None if they have left."""
            member = interaction.guild.get_member(user_id)
            return member.display_name if member else None

        first, *more = signed_messages(response.text, signature(response, current_name, phrases))
        nobody = discord.AllowedMentions.none()  # it never pings, whatever a moderator wrote in it
        try:
            await interaction.response.send_message(first, allowed_mentions=nobody)
        except discord.HTTPException as error:
            log.error("Could not post a response from the Archive: %s", error)
            await interaction.response.send_message(phrases["post_failed"], ephemeral=True)
            return
        try:
            for message in more:
                await interaction.followup.send(message, allowed_mentions=nobody)
        except discord.HTTPException as error:
            # The response itself is there, so there is nothing to tell the person who asked.
            log.error("Could not post the names under a response from the Archive: %s", error)

    @app_commands.command(name="archlist", description=phrases["list_description"])
    async def archlist(interaction: discord.Interaction):
        """List all names. Only the person who asked sees it."""
        if await refuse_if_off(interaction):
            return
        first, *more = list_messages(bot.archive, phrases)
        await interaction.response.send_message(first, ephemeral=True)
        for message in more:
            await interaction.followup.send(message, ephemeral=True)

    @app_commands.command(name="archadd", description=phrases["add_description"])
    async def archadd(interaction: discord.Interaction):
        """Moderators and Archive editors: open an empty form."""
        if await refuse_if_not_editor(bot, interaction) or await refuse_if_off(interaction):
            return
        await interaction.response.send_modal(ResponseForm(bot))

    @app_commands.command(name="archedit", description=phrases["edit_description"])
    @app_commands.describe(name=phrases["name_description"])
    @app_commands.autocomplete(name=name_suggestions)
    async def archedit(interaction: discord.Interaction, name: str):
        """Moderators and Archive editors: open the form with the current name and text."""
        if await refuse_if_not_editor(bot, interaction) or await refuse_if_off(interaction):
            return
        response = bot.archive.get(name_key(name))
        if response is None:
            await interaction.response.send_message(phrases["unknown"], ephemeral=True)
            return
        await interaction.response.send_modal(ResponseForm(bot, response))

    @app_commands.command(name="archremove", description=phrases["remove_description"])
    @app_commands.describe(name=phrases["name_description"])
    @app_commands.autocomplete(name=name_suggestions)
    async def archremove(interaction: discord.Interaction, name: str):
        """Moderators and Archive editors: delete a response."""
        if await refuse_if_not_editor(bot, interaction) or await refuse_if_off(interaction):
            return
        response = bot.archive.get(name_key(name))
        if response is None:
            answer = phrases["unknown"]
        elif store(bot, without_response(bot.archive, name)):
            answer = phrases["removed"].format(name=discord.utils.escape_markdown(response.name))
        else:
            answer = phrases["not_saved"]
        await interaction.response.send_message(answer, ephemeral=True)

    for command in (arch, archlist, archadd, archedit, archremove):
        bot.tree.add_command(command, guild=bot.guild)
