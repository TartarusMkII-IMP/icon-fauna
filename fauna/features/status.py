"""/faunastatus: shows Fauna's price data status and her feature switches.

Anyone can use it. The reply is ephemeral (only the person who asked sees it), and there is a
per-person cooldown (config: cooldowns.status) so nobody can make Fauna spam it. It cannot be
switched off. Everyone sees the same report.

The report shows: the price data status (healthy, stale or failed), the time and age of the newest
data, the last pull's time and whether it worked, and every feature switch.

Like the other features: plain, testable functions first, the small Discord part at the bottom.
"""

from datetime import datetime

import discord
from discord import app_commands

from fauna.features.admin import FEATURES
from fauna.features.mat import Cooldown
from fauna.prices import parse_timestamp
from fauna.state import feature_enabled


# ---------------------------------------------------------------------------
# Part 1: plain functions
# ---------------------------------------------------------------------------

def discord_time(moment: datetime) -> str:
    """Write a time so Discord shows it in each reader's local time, e.g. <t:1765004470:f>."""
    return f"<t:{int(moment.timestamp())}:f>"


def describe_age(older: datetime, now: datetime) -> str:
    """How long ago something was, in plain words: "5 hours", "2 days 3 hours", "12 minutes"."""
    minutes = max(0, int((now - older).total_seconds() // 60))
    days, minutes = divmod(minutes, 24 * 60)
    hours, minutes = divmod(minutes, 60)
    if days:
        return f"{days} day{'s' if days != 1 else ''} {hours} hour{'s' if hours != 1 else ''}"
    if hours:
        return f"{hours} hour{'s' if hours != 1 else ''}"
    return f"{minutes} minute{'s' if minutes != 1 else ''}"


def status_report(state: dict, prices_data, now: datetime, phrases: dict) -> str:
    """Build the /faunastatus text from plain data. `phrases` is the [phrases.status] section."""
    lines = [phrases["status_line"].format(status=state.get("status") or "unknown")]

    if prices_data is not None and prices_data.newest_timestamp is not None:
        lines.append(phrases["newest_line"].format(
            time=discord_time(prices_data.newest_timestamp),
            age=describe_age(prices_data.newest_timestamp, now)))
    else:
        lines.append(phrases["newest_none"])

    if state.get("last_pull_time"):
        result = phrases["pull_worked"] if state.get("last_pull_ok") else phrases["pull_failed"]
        lines.append(phrases["last_pull_line"].format(
            time=discord_time(parse_timestamp(state["last_pull_time"])), result=result))
    else:
        lines.append(phrases["last_pull_none"])

    switches = " · ".join(
        f"{name} {'on' if feature_enabled(state, name) else 'off'}" for name in FEATURES)
    lines.append(phrases["features_line"].format(features=switches))
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Part 2: the Discord part
# ---------------------------------------------------------------------------

def setup(bot) -> None:
    """Register /faunastatus. Called once at start-up by bot.py."""
    phrases = bot.config["phrases"]["status"]
    cooldown = Cooldown(bot.config["cooldowns"]["status"])

    @app_commands.command(name="faunastatus", description=phrases["description"])
    async def faunastatus(interaction: discord.Interaction):
        """Show the data status and the feature switches (only the person who asked sees it)."""
        now = bot.clock_seconds()
        wait = cooldown.seconds_left(interaction.user.id, now)
        if wait:
            await interaction.response.send_message(
                phrases["cooldown"].format(seconds=wait), ephemeral=True)
            return
        cooldown.record_use(interaction.user.id, now)
        text = status_report(bot.state, bot.prices, bot.now_utc(), phrases)
        await interaction.response.send_message(text, ephemeral=True)

    bot.tree.add_command(faunastatus, guild=bot.guild)
