"""/faunasay [channel] [text]: the owner posts a message as Fauna.

Only the owner (config: users.owner) can use it; this is checked on every use.
The channel is picked with Discord's channel picker. The text is posted exactly as typed, and
mentions work as typed, including @everyone (Fauna needs the Mention Everyone permission for that).
The owner gets a short confirmation only they can see.

Like the other features: plain, testable functions first, the small Discord part at the bottom.
"""

import discord
from discord import app_commands

from fauna.state import feature_enabled

FEATURE = "faunasay"


# ---------------------------------------------------------------------------
# Part 1: plain functions
# ---------------------------------------------------------------------------

def is_owner(user_id: int, owner_id: int) -> bool:
    """True if this person is the owner."""
    return user_id == owner_id


def say_mentions() -> discord.AllowedMentions:
    """Let the owner's message ping exactly what it says: @everyone, roles and people."""
    return discord.AllowedMentions(everyone=True, roles=True, users=True)


# ---------------------------------------------------------------------------
# Part 2: the Discord part
# ---------------------------------------------------------------------------

def setup(bot) -> None:
    """Register /faunasay. Called once at start-up by bot.py."""
    phrases = bot.config["phrases"]["say"]

    @app_commands.command(name="faunasay", description=phrases["description"])
    @app_commands.describe(channel=phrases["channel_description"], text=phrases["text_description"])
    async def faunasay(interaction: discord.Interaction, channel: discord.TextChannel, text: str):
        """Post `text` in `channel` as Fauna."""
        if not is_owner(interaction.user.id, bot.config["users"]["owner"]):
            await interaction.response.send_message(phrases["refused"], ephemeral=True)
            return
        if not feature_enabled(bot.state, FEATURE):
            await interaction.response.send_message(
                bot.config["phrases"]["common"]["disabled"], ephemeral=True)
            return
        await channel.send(text, allowed_mentions=say_mentions())
        await interaction.response.send_message(phrases["posted"], ephemeral=True)

    bot.tree.add_command(faunasay, guild=bot.guild)
