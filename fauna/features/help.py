"""/faunahelp: lists the commands the person may use. All replies are ephemeral (only they see them).

- Everyone gets a first message with the public commands.
- Moderators also get a second, separate message: the public commands plus the moderator ones.
- Archive editors who are not moderators get a second message with only the commands that change the
  Archive.
- The owner also sees /faunasay (in the moderator message, or on its own if not a moderator).

All commands are listed in ONE table below (COMMANDS). To add a command to the help later,
add one row there and its description (and example, if any) to [phrases.help] in config.toml.
"""

from dataclasses import dataclass

import discord
from discord import app_commands

from fauna.features.admin import is_moderator
from fauna.features.arch import can_edit_archive
from fauna.features.say import is_owner
from fauna.state import feature_enabled

FEATURE = "faunahelp"

# Who may see a command in the help.
# EDITOR commands are for Archive editors, and for moderators too.
PUBLIC, MODERATOR, EDITOR, OWNER = "public", "moderator", "editor", "owner"


@dataclass(frozen=True)
class HelpRow:
    """One command in the help list."""

    name: str      # e.g. "mat"; its description is [phrases.help] mat
    usage: str     # what to type after the name, e.g. " [ticker] [market]" (or "")
    audience: str  # PUBLIC, MODERATOR, EDITOR or OWNER


# The one table of commands, in the order they are listed.
COMMANDS = [
    HelpRow("mat", " [ticker] [market]", PUBLIC),
    HelpRow("arch", " [name]", PUBLIC),
    HelpRow("archlist", "", PUBLIC),
    HelpRow("report", "", PUBLIC),
    HelpRow("faunastatus", "", PUBLIC),
    HelpRow("faunacredits", "", PUBLIC),
    HelpRow("faunahelp", "", PUBLIC),
    HelpRow("faunapull", "", MODERATOR),
    HelpRow("faunatoggle", " [feature] [on/off]", MODERATOR),
    HelpRow("archadd", "", EDITOR),
    HelpRow("archedit", " [name]", EDITOR),
    HelpRow("archremove", " [name]", EDITOR),
    HelpRow("faunasay", " [channel] [text]", OWNER),
]


# ---------------------------------------------------------------------------
# Part 1: plain functions
# ---------------------------------------------------------------------------

def help_line(row: HelpRow, phrases: dict) -> str:
    """One line of help, e.g. "**/mat** [ticker] [market]: Look up ... Example: `/mat rat nc1`"."""
    line = phrases["line"].format(
        command=row.name, usage=row.usage, description=phrases[row.name])
    example = phrases.get(f"{row.name}_example")
    if example:
        line += phrases["example"].format(example=example)
    return line


def build_help(role_ids, user_id: int, config: dict) -> list[str]:
    """Return the help messages for this person, in the order to send them.

    1 message for ordinary members, 2 for moderators and for Archive editors (the second never
    replaces the first), and the owner also sees /faunasay.
    """
    phrases = config["phrases"]["help"]
    moderator = is_moderator(role_ids, config["roles"]["moderator"])
    owner = is_owner(user_id, config["users"]["owner"])

    def section(header: str, audiences) -> str:
        lines = [help_line(row, phrases) for row in COMMANDS if row.audience in audiences]
        return "\n".join([header] + lines)

    messages = [section(phrases["public_header"], {PUBLIC})]
    if moderator:
        audiences = {PUBLIC, MODERATOR, EDITOR} | ({OWNER} if owner else set())
        messages.append(section(phrases["moderator_header"], audiences))
        return messages
    if can_edit_archive(role_ids, config["roles"]):
        messages.append(section(phrases["editor_header"], {EDITOR}))
    if owner:
        messages.append(section(phrases["owner_header"], {OWNER}))
    return messages


# ---------------------------------------------------------------------------
# Part 2: the Discord part
# ---------------------------------------------------------------------------

def setup(bot) -> None:
    """Register /faunahelp. Called once at start-up by bot.py."""

    @app_commands.command(name="faunahelp",
                          description=bot.config["phrases"]["help"]["description"])
    async def faunahelp(interaction: discord.Interaction):
        """Send the help messages for this person (only they see them)."""
        if not feature_enabled(bot.state, FEATURE):
            await interaction.response.send_message(
                bot.config["phrases"]["common"]["disabled"], ephemeral=True)
            return
        role_ids = [role.id for role in getattr(interaction.user, "roles", [])]
        first, *more = build_help(role_ids, interaction.user.id, bot.config)
        await interaction.response.send_message(first, ephemeral=True)
        for message in more:
            # A follow-up is a separate message, so it never replaces the first one.
            await interaction.followup.send(message, ephemeral=True)

    bot.tree.add_command(faunahelp, guild=bot.guild)
