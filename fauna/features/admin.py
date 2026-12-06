"""Moderator commands: /faunastatus, /faunapull and /faunatoggle.

Only members with the moderator role (config: roles.moderator) can use them. Anyone else gets
a refusal that only they can see. All replies here are ephemeral (only the moderator sees them).

- /faunastatus: the price data status, how old the data is, the last pull, and the feature switches.
- /faunapull: download fresh price data now (with a cooldown, config: cooldowns.force_pull).
- /faunatoggle [feature] [on/off]: switch a feature on or off. Saved in data/state.json, so the
  switches survive a restart.

Like the other features: plain, testable functions first, the small Discord part at the bottom.
"""

from datetime import datetime

import discord
from discord import app_commands

from fauna.features.mat import Cooldown
from fauna.prices import parse_timestamp
from fauna.state import feature_enabled

# Every feature that can be switched on or off, in the order they are listed.
FEATURES = ("welcome", "mat", "triggers", "faunasay", "faunacredits", "faunahelp", "pricepull")


# ---------------------------------------------------------------------------
# Part 1: plain functions
# ---------------------------------------------------------------------------

def is_moderator(role_ids, moderator_role_id: int) -> bool:
    """True if one of the person's roles is the moderator role."""
    return moderator_role_id in set(role_ids)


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
    """Build the /faunastatus text from plain data."""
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


def set_feature(state: dict, feature: str, on: bool) -> None:
    """Switch a feature on or off in the state. The caller saves the state afterwards."""
    if feature not in FEATURES:
        raise ValueError(f"unknown feature {feature!r}")
    state.setdefault("features", {})[feature] = on


# ---------------------------------------------------------------------------
# Part 2: the Discord part
# ---------------------------------------------------------------------------

def setup(bot) -> None:
    """Register the three moderator commands. Called once at start-up by bot.py."""
    phrases = bot.config["phrases"]["admin"]
    pull_cooldown = Cooldown(bot.config["cooldowns"]["force_pull"])
    moderator_role = bot.config["roles"]["moderator"]

    async def refuse_if_not_moderator(interaction: discord.Interaction) -> bool:
        """Send the refusal and return True if the person is not a moderator."""
        role_ids = [role.id for role in getattr(interaction.user, "roles", [])]
        if is_moderator(role_ids, moderator_role):
            return False
        await interaction.response.send_message(phrases["refused"], ephemeral=True)
        return True

    @app_commands.command(name="faunastatus", description=phrases["status_description"])
    async def faunastatus(interaction: discord.Interaction):
        """Show the data status and the feature switches."""
        if await refuse_if_not_moderator(interaction):
            return
        text = status_report(bot.state, bot.prices, bot.now_utc(), phrases)
        await interaction.response.send_message(text, ephemeral=True)

    @app_commands.command(name="faunapull", description=phrases["pull_description"])
    async def faunapull(interaction: discord.Interaction):
        """Download fresh price data now."""
        if await refuse_if_not_moderator(interaction):
            return
        now = bot.clock_seconds()
        # One cooldown for everyone (key 0): the pull is shared, not per person.
        wait = pull_cooldown.seconds_left(0, now)
        if wait:
            await interaction.response.send_message(
                phrases["pull_cooldown"].format(seconds=wait), ephemeral=True)
            return
        pull_cooldown.record_use(0, now)
        # The download can take longer than Discord's 3-second limit, so answer first...
        await interaction.response.send_message(phrases["pull_started"], ephemeral=True)
        status = await bot.pull_now()
        # ...then send the result as a follow-up.
        await interaction.followup.send(phrases["pull_finished"].format(status=status),
                                        ephemeral=True)

    @app_commands.command(name="faunatoggle", description=phrases["toggle_description"])
    @app_commands.describe(feature=phrases["toggle_feature_description"],
                           setting=phrases["toggle_setting_description"])
    @app_commands.choices(
        feature=[app_commands.Choice(name=name, value=name) for name in FEATURES],
        setting=[app_commands.Choice(name="on", value="on"),
                 app_commands.Choice(name="off", value="off")],
    )
    async def faunatoggle(interaction: discord.Interaction,
                          feature: app_commands.Choice[str], setting: app_commands.Choice[str]):
        """Switch a feature on or off, and save it."""
        if await refuse_if_not_moderator(interaction):
            return
        set_feature(bot.state, feature.value, setting.value == "on")
        bot.save()
        await interaction.response.send_message(
            phrases["toggled"].format(feature=feature.value, setting=setting.value), ephemeral=True)

    for command in (faunastatus, faunapull, faunatoggle):
        bot.tree.add_command(command, guild=bot.guild)
