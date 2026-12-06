"""/faunacredits: posts the credits text from config.toml ([credits] text). Anyone can use it."""

import discord
from discord import app_commands

from fauna.state import feature_enabled

FEATURE = "faunacredits"


def setup(bot) -> None:
    """Register /faunacredits. Called once at start-up by bot.py."""

    @app_commands.command(name="faunacredits",
                          description=bot.config["phrases"]["credits"]["description"])
    async def faunacredits(interaction: discord.Interaction):
        """Post the credits text (public, so everyone sees the thanks)."""
        if not feature_enabled(bot.state, FEATURE):
            await interaction.response.send_message(
                bot.config["phrases"]["common"]["disabled"], ephemeral=True)
            return
        await interaction.response.send_message(bot.config["credits"]["text"])

    bot.tree.add_command(faunacredits, guild=bot.guild)
