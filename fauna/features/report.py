"""Private reports: a member tells the moderators something without anyone else noticing.

Two ways to start one, both opening the same private form:
- /report, in any channel;
- right-click a message > Apps > "Report to moderators" (press and hold on a phone). The report then
  includes a copy of that message, which stays readable if the original is deleted.

Fauna posts the report in the private reports channel ([channels] reports), pinging the moderators.

Privacy rules for this file:
- Fauna saves nothing about reports. The reports channel is the only record.
- The error log never holds the report, the copied message, or who was involved.
- Never use bot.post_admin here: it posts in the PUBLIC admin channel and logs the whole text.

Like the other features: plain, testable functions first, the Discord part at the bottom.
"""

import logging
from datetime import datetime

import discord
from discord import app_commands

from fauna.features.mat import EMBED_COLOUR, Cooldown
from fauna.features.status import discord_time
from fauna.state import feature_enabled

log = logging.getLogger("fauna")

FEATURE = "report"

MAX_REPORT = 1500         # characters in a report, so that a copied message still fits beside it
MAX_CARD_TEXT = 4096      # Discord's limit for the main text of one card
MAX_ALL_CARDS = 6000      # Discord's limit for all cards on one message together
FORM_SECONDS = 24 * 3600  # an open form is forgotten after a day, so abandoned ones do not pile up


# ---------------------------------------------------------------------------
# Part 1: plain functions
# ---------------------------------------------------------------------------

def person_line(person) -> str:
    """A mention plus the username, since a mention alone can show as a bare number."""
    return f"<@{person.id}> ({discord.utils.escape_markdown(person.name)})"


def shorten(text: str, room: int) -> str:
    """Cut a text to at most `room` characters, ending in … if something was cut."""
    return text if len(text) <= room else text[:max(0, room - 1)] + "…"


def build_cards(text: str, sender, channel_id: int, sent_at: datetime, message,
                phrases: dict) -> list[discord.Embed]:
    """Build the cards for the reports channel: the report, and a copy of the message if there is one.

    Everything people typed goes inside the cards, because Discord never pings anyone from a card.
    message: the reported message, or None when the report came from /report
    """
    report = discord.Embed(title=phrases["card_title"], description=text, colour=EMBED_COLOUR)
    report.add_field(name=phrases["sender_label"], value=person_line(sender))
    report.add_field(name=phrases["channel_label"], value=f"<#{channel_id}>")
    report.add_field(name=phrases["time_label"], value=discord_time(sent_at))
    if message is None:
        return [report]

    copy = discord.Embed(title=phrases["message_title"], colour=EMBED_COLOUR)
    copy.add_field(name=phrases["author_label"], value=person_line(message.author))
    copy.add_field(name=phrases["written_label"], value=discord_time(message.created_at))
    copy.add_field(name=phrases["link_label"], value=message.jump_url, inline=False)
    if message.attachments:
        copy.add_field(name=phrases["files_label"], value=str(len(message.attachments)))
    room = min(MAX_CARD_TEXT, MAX_ALL_CARDS - len(report) - len(copy))
    copy.description = shorten(message.content or phrases["no_text"], room)
    return [report, copy]


# ---------------------------------------------------------------------------
# Part 2: the Discord part
# ---------------------------------------------------------------------------

async def deliver(bot, cards: list[discord.Embed]) -> bool:
    """Post a report in the reports channel. Returns True only if Discord accepted it.

    A failure is logged with the channel ID and the kind of error only. The error's own text is
    left out on purpose, so nothing about the report can end up in the log.
    """
    channel_id = bot.config["channels"]["reports"]
    role_id = bot.config["roles"]["moderator"]
    channel = bot.get_channel(channel_id)
    if channel is None:
        log.error("A report could not be delivered: channel %s was not found (check [channels] "
                  "reports in config.toml and that Fauna can see it).", channel_id)
        return False
    try:
        await channel.send(
            bot.config["phrases"]["report"]["posted"].format(role=f"<@&{role_id}>"),
            embeds=cards,
            # The moderator role is the only thing this message may ping.
            allowed_mentions=discord.AllowedMentions(
                everyone=False, users=False, replied_user=False,
                roles=[discord.Object(role_id)]),
        )
    except Exception as error:  # whatever went wrong, the member must hear it was not delivered
        kind = type(error).__name__
        if isinstance(error, discord.HTTPException):
            kind += f", Discord error code {error.code}"
        log.error("A report could not be delivered to channel %s: %s", channel_id, kind)
        return False
    return True


class ReportForm(discord.ui.Modal):
    """The private form: a notice, and one box for what happened."""

    def __init__(self, bot, cooldown: Cooldown, message=None):
        """`message` is the reported message, or None when started with /report."""
        phrases = bot.config["phrases"]["report"]
        super().__init__(title=phrases["form_title"], timeout=FORM_SECONDS)
        self.bot = bot
        self.cooldown = cooldown
        self.message = message
        self.text_box = discord.ui.TextInput(
            style=discord.TextStyle.paragraph, max_length=MAX_REPORT)
        self.add_item(discord.ui.TextDisplay(phrases["form_notice"]))
        self.add_item(discord.ui.Label(text=phrases["text_label"], component=self.text_box))

    async def on_submit(self, interaction: discord.Interaction) -> None:
        """Runs when the member sends the form: deliver it, then say whether that worked."""
        phrases = self.bot.config["phrases"]["report"]
        text = self.text_box.value.strip()
        if not text:
            await interaction.response.send_message(phrases["blank"], ephemeral=True)
            return
        # Discord wants an answer within 3 seconds and posting may take longer, so first show a
        # private "thinking" message. The first follow-up below replaces it.
        await interaction.response.defer(ephemeral=True, thinking=True)
        cards = build_cards(text, interaction.user, interaction.channel_id, self.bot.now_utc(),
                            self.message, phrases)
        if await deliver(self.bot, cards):
            self.cooldown.record_use(interaction.user.id, self.bot.clock_seconds())
            await interaction.followup.send(phrases["delivered"], ephemeral=True)
        else:
            await interaction.followup.send(phrases["not_delivered"], ephemeral=True)
            await interaction.followup.send(text, ephemeral=True)  # so they can copy it

    async def on_error(self, interaction: discord.Interaction, error: Exception) -> None:
        """Log an unexpected problem by its kind only: discord.py's own log line says far more."""
        log.error("A problem while handling a report form: %s", type(error).__name__)


def setup(bot) -> None:
    """Register /report and the right-click command. Called once at start-up by bot.py."""
    phrases = bot.config["phrases"]["report"]
    cooldown = Cooldown(bot.config["cooldowns"]["report"])  # shared by both ways

    async def open_form(interaction: discord.Interaction, message=None) -> None:
        """Check the switch and the cooldown, then open the form.

        Both are checked before the form opens, so nobody types a report only to have it refused.
        """
        if not feature_enabled(bot.state, FEATURE):
            await interaction.response.send_message(
                bot.config["phrases"]["common"]["disabled"], ephemeral=True)
            return
        wait = cooldown.seconds_left(interaction.user.id, bot.clock_seconds())
        if wait:
            await interaction.response.send_message(
                phrases["cooldown"].format(seconds=wait), ephemeral=True)
            return
        await interaction.response.send_modal(ReportForm(bot, cooldown, message))

    @app_commands.command(name="report", description=phrases["description"])
    async def report(interaction: discord.Interaction):
        """Open the form for a report about anything."""
        await open_form(interaction)

    async def report_message(interaction: discord.Interaction, message: discord.Message):
        """Open the form for a report about the message that was right-clicked."""
        await open_form(interaction, message)

    bot.tree.add_command(report, guild=bot.guild)
    bot.tree.add_command(
        app_commands.ContextMenu(name=phrases["menu_name"], callback=report_message),
        guild=bot.guild)
