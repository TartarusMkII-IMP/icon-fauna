"""Moderator commands: /faunapull and /faunatoggle.

Only members with the moderator role (config: roles.moderator) can use them. Anyone else gets
a refusal that only they can see. All replies here are ephemeral (only the moderator sees them).

- /faunapull: download fresh price data now (with a cooldown, config: cooldowns.force_pull).
- /faunatoggle [feature] [on/off]: switch a feature on or off. Saved in data/state.json, so the
  switches survive a restart.
(/faunastatus used to live here; it is open to everyone now, so it has its own file, status.py.)

Like the other features: plain, testable functions first, the small Discord part at the bottom.
"""

import discord
from discord import app_commands

from fauna.features.mat import Cooldown

# Every feature that can be switched on or off, in the order they are listed.
FEATURES = ("welcome", "mat", "archive", "report", "triggers", "ticker-emojis", "faunasay",
            "faunacredits", "faunahelp", "pricepull")


# ---------------------------------------------------------------------------
# Part 1: plain functions
# ---------------------------------------------------------------------------

def is_moderator(role_ids, moderator_role_id: int) -> bool:
    """True if one of the person's roles is the moderator role."""
    return moderator_role_id in set(role_ids)


def set_feature(state: dict, feature: str, on: bool) -> None:
    """Switch a feature on or off in the state. The caller saves the state afterwards."""
    if feature not in FEATURES:
        raise ValueError(f"unknown feature {feature!r}")
    state.setdefault("features", {})[feature] = on


# ---------------------------------------------------------------------------
# Part 2: the Discord part
# ---------------------------------------------------------------------------

async def refuse_if_not_moderator(bot, interaction: discord.Interaction) -> bool:
    """Send the refusal and return True if the person is not a moderator.

    Both moderator commands use this one check. (The Archive has its own, which also lets Archive
    editors in: see arch.py.)
    """
    role_ids = [role.id for role in getattr(interaction.user, "roles", [])]
    if is_moderator(role_ids, bot.config["roles"]["moderator"]):
        return False
    await interaction.response.send_message(
        bot.config["phrases"]["admin"]["refused"], ephemeral=True)
    return True


def setup(bot) -> None:
    """Register the two moderator commands. Called once at start-up by bot.py."""
    phrases = bot.config["phrases"]["admin"]
    pull_cooldown = Cooldown(bot.config["cooldowns"]["force_pull"])

    @app_commands.command(name="faunapull", description=phrases["pull_description"])
    async def faunapull(interaction: discord.Interaction):
        """Download fresh price data now."""
        if await refuse_if_not_moderator(bot, interaction):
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
        if await refuse_if_not_moderator(bot, interaction):
            return
        set_feature(bot.state, feature.value, setting.value == "on")
        bot.save()
        await interaction.response.send_message(
            phrases["toggled"].format(feature=feature.value, setting=setting.value), ephemeral=True)

    for command in (faunapull, faunatoggle):
        bot.tree.add_command(command, guild=bot.guild)
