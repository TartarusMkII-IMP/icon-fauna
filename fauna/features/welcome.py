"""Welcome post for new members, in the welcome channel.

When someone joins the server (and is not a bot), Fauna posts the welcome text from config.toml
in the welcome channel, with an @mention of the new member and a link to the rules channel.
Nobody is ever sent a DM. Fauna keeps no list of who was welcomed, so someone who leaves and
rejoins is simply welcomed again.

Like the other features, this file has a plain part (testable without Discord) and a small
Discord part at the bottom.
"""

import logging

import discord

from fauna.state import feature_enabled

log = logging.getLogger("fauna")

FEATURE = "welcome"  # the name used for this feature's on/off switch (Step 4)


# ---------------------------------------------------------------------------
# Part 1: plain functions
# ---------------------------------------------------------------------------

def channel_link(channel_id: int) -> str:
    """Discord shows <#123> as a clickable link to channel 123."""
    return f"<#{channel_id}>"


def user_mention(user_id: int) -> str:
    """Discord shows <@123> as an @mention of user 123."""
    return f"<@{user_id}>"


def build_welcome(member_id: int, member_is_bot: bool, state: dict, config: dict) -> str | None:
    """Return the welcome text for a new member, or None if no welcome should be posted.

    No welcome for bots, or when the welcome feature is switched off.
    """
    if member_is_bot or not feature_enabled(state, FEATURE):
        return None
    return config["phrases"]["welcome"]["text"].format(
        user=user_mention(member_id),
        rules=channel_link(config["channels"]["rules"]),
    )


def welcome_mentions(member) -> discord.AllowedMentions:
    """Allow the welcome to ping only the new member: no @everyone, no roles, nobody else."""
    return discord.AllowedMentions(everyone=False, roles=False, users=[member], replied_user=False)


# ---------------------------------------------------------------------------
# Part 2: the Discord part
# ---------------------------------------------------------------------------

def setup(bot) -> None:
    """Listen for people joining. Called once at start-up by bot.py."""

    async def on_member_join(member: discord.Member):
        """Runs every time someone joins a server Fauna is in."""
        if member.guild.id != bot.config["discord"]["guild_id"]:
            return  # only our one server
        text = build_welcome(member.id, member.bot, bot.state, bot.config)
        if text is None:
            return
        channel_id = bot.config["channels"]["welcome"]
        channel = bot.get_channel(channel_id)
        if channel is None:
            log.error("Welcome not posted: channel %s was not found (check [channels] welcome "
                      "in config.toml and that Fauna can see it).", channel_id)
            return
        try:
            await channel.send(text, allowed_mentions=welcome_mentions(member))
        except discord.HTTPException as error:
            # For example, Fauna lacks permission to post there. Logged without member details.
            log.error("Welcome not posted in channel %s: %s", channel_id, error)

    bot.add_listener(on_member_join, "on_member_join")
