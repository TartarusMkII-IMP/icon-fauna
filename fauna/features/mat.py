"""/mat: price and volume lookup for one item on one market.

Examples: /mat rat (uses the default market, IC1) and /mat rat nc1.
While someone types in the ticker box, Discord asks Fauna for suggestions (autocomplete), and she
answers with matching items from materials.csv, like "RAT - Basic Rations".
The reply is a public embed (a card) holding one line of text and a picture, drawn by
fauna/matcard.py: the 7-day average price, the 7-day volume, the estimated daily volume, the target
production (10% of the daily volume) and the price on every exchange.
When there is no picture (no trades on that market, or drawing failed) she sends the plain card, which
has the same numbers as text.
Failure messages (such as an unknown ticker) are only seen by the person who typed the command.

This file has two parts:
  1. Plain functions that decide what to reply (no Discord inside, so they can be tested offline).
  2. A small Discord part at the bottom that collects the inputs, calls those functions and sends
     the reply.
"""

import asyncio
import io
import logging
from dataclasses import dataclass, field
from datetime import datetime

import discord
from discord import app_commands

from fauna import matcard, prices as prices_module
from fauna.config import EXCHANGES
from fauna.names import display_name
from fauna.state import feature_enabled

log = logging.getLogger("fauna")

PICTURE_NAME = "mat.png"  # what the attached picture is called in Discord

# Embed side colour: a soft glowing green, to match Fauna's look.
EMBED_COLOUR = 0x3DDC84


# ---------------------------------------------------------------------------
# Part 1: plain functions
# ---------------------------------------------------------------------------

@dataclass
class MatCard:
    """Everything needed to draw the /mat reply card, as plain data."""

    title: str
    fields: list[tuple[str, str]] = field(default_factory=list)  # (label, value) pairs
    warning: str | None = None        # the stale notice, if any
    footer: str = ""
    timestamp: datetime | None = None  # Discord shows this in each reader's local time
    # For the reply with a picture. Without trades there is no picture, and the title and fields
    # above are shown instead (the "plain card").
    text_line: str = ""
    picture: matcard.CardData | None = None


@dataclass
class MatProblem:
    """A failure message for /mat (unknown ticker, failed lookup...)."""

    text: str


def format_number(value, decimals: int = 2) -> str:
    """Write a number with thousands separators, e.g. 81824.14 -> "81,824.14", 572769 -> "572,769".

    Whole numbers (like the 7-day volume) are shown without decimals.
    """
    if isinstance(value, int):
        return f"{value:,}"
    return f"{value:,.{decimals}f}"


def build_mat_reply(ticker, market, prices_data, materials, stale, config) -> MatCard | MatProblem:
    """Decide what /mat answers, from plain inputs.

    ticker / market: what the person typed (any capitalisation; market may be None for the default)
    prices_data: the loaded PriceData, or None if nothing has been downloaded yet
    materials: the item names from materials.csv
    stale: True if the newest price data is older than prices.stale_after_days. This is checked
           from the data itself, so the warning also shows while pulls are failing.
    config: the loaded settings
    """
    phrases = config["phrases"]["mat"]
    ticker = ticker.strip().upper()
    market = (market or config["prices"]["default_market"]).strip().upper()

    # 1. No price copy at all yet.
    if prices_data is None:
        return MatProblem(phrases["no_data"])

    # 2. A ticker that is in neither the name list nor the price data.
    known_in_prices = any(key.split(".")[0] == ticker for key in prices_data.entries)
    if ticker not in materials and not known_in_prices:
        return MatProblem(phrases["unknown_ticker"])

    # 3. A known ticker, but nothing for it on this market.
    entry = prices_module.find_entry(prices_data, ticker, market)
    full_ticker = f"{ticker}.{market}"
    if entry is None:
        return MatProblem(phrases["no_entry"].format(full_ticker=full_ticker))

    # 4. Build the card.
    share = config["prices"]["target_share"]
    card = MatCard(
        title=phrases["title"].format(
            name=display_name(materials, ticker), ticker=ticker, market=market),
        footer=phrases["footer"],
        timestamp=_entry_time(entry),
    )
    if prices_module.has_trades(entry):
        card.fields = [
            (phrases["vwap_label"], format_number(entry["VWAP7D"])),
            (phrases["volume_label"], format_number(entry["Traded7D"])),
            (phrases["daily_label"], format_number(float(entry["AverageTraded7D"]))),
            (phrases["target_label"].format(percent=_percent(share)),
             format_number(prices_module.target_production(entry["AverageTraded7D"], share))),
        ]
        card.text_line = phrases["text_line"].format(
            ticker=ticker, market=market, percent=_percent(share),
            price=_price(entry["VWAP7D"]), target=card.fields[3][1])
        card.picture = _picture_data(card, ticker, market, prices_data, materials, config)
    else:
        card.fields = [(phrases["no_trades"], "​")]  # ​ is an invisible filler value

    # 5. Stale data: add the notice.
    if stale:
        card.warning = phrases["stale_warning"].format(
            days=f"{config['prices']['stale_after_days']:g}")  # :g writes 2.0 as "2"
    return card


def _price(value) -> str:
    """Write a price, always with two decimals: 2120000 -> "2,120,000.00"."""
    return format_number(float(value))


def _picture_data(card: MatCard, ticker, market, prices_data, materials, config) -> matcard.CardData:
    """Gather what the picture shows. The numbers come from the plain card, so the two always agree."""
    phrases = config["phrases"]["mat"]
    _, volume, daily, target = [value for _, value in card.fields]
    prices = {}
    for code in EXCHANGES:
        entry = prices_module.find_entry(prices_data, ticker, code)
        # No entry, or no trades: never treated as a price of 0.
        traded = entry is not None and prices_module.has_trades(entry)
        prices[code] = float(entry["VWAP7D"]) if traded else None
    material = materials.get(ticker)
    return matcard.CardData(
        name=display_name(materials, ticker),
        category=material.category if material else "",
        ticker=ticker,
        market=market,
        numbers=[
            (phrases["card_price"], _price(prices[market]), ""),
            (phrases["card_volume"], volume, ""),
            (phrases["card_daily"], daily, phrases["card_target"].format(
                percent=_percent(config["prices"]["target_share"]), target=target)),
        ],
        strips_label=phrases["card_exchanges"],
        prices=prices,
        no_trades=phrases["card_no_trades"],
    )


def _entry_time(entry: dict) -> datetime | None:
    """The time refined-prices last updated this entry, or None if it has none."""
    try:
        return prices_module.parse_timestamp(entry["Timestamp"]) if entry["Timestamp"] else None
    except ValueError:
        return None


def _percent(share: float) -> str:
    """Turn a share into a tidy percentage: 0.10 -> "10", 0.125 -> "12.5"."""
    return f"{share * 100:g}"


MAX_SUGGESTIONS = 25  # the most suggestions Discord accepts in one answer


def suggest_tickers(text: str, materials) -> list[tuple[str, str]]:
    """Find items matching what someone has typed so far in the /mat ticker box.

    Returns up to 25 (label, ticker) pairs, e.g. ("RAT - Basic Rations", "RAT"). The label is what
    the person sees; the ticker is what gets filled in. Capitals are ignored. Order:
      1. the ticker that matches exactly;
      2. tickers that start with the text;
      3. readable names that start with the text;
      4. readable names that contain the text.
    Within each group, alphabetical by ticker, and no item appears twice.
    An empty box gets no suggestions.
    """
    typed = text.strip().casefold()
    if not typed:
        return []

    def name_of(material) -> str:
        return material.readable_name.casefold()

    groups = [
        [m for m in materials.values() if m.ticker.casefold() == typed],
        [m for m in materials.values() if m.ticker.casefold().startswith(typed)],
        [m for m in materials.values() if name_of(m).startswith(typed)],
        [m for m in materials.values() if typed in name_of(m)],
    ]
    results, seen = [], set()
    for group in groups:
        for material in sorted(group, key=lambda m: m.ticker):
            if material.ticker in seen:
                continue
            seen.add(material.ticker)
            label = f"{material.ticker} - {display_name(materials, material.ticker)}"
            results.append((label[:100], material.ticker))  # Discord allows 100 characters
            if len(results) == MAX_SUGGESTIONS:
                return results
    return results


class Cooldown:
    """A per-person cooldown kept in memory only (nothing is saved to disk).

    It remembers when each person last used the command, and forgets them once their
    cooldown has passed, so the list never grows.
    """

    def __init__(self, seconds: float):
        self.seconds = seconds
        self._last_use: dict[int, float] = {}

    def seconds_left(self, person_id: int, now: float) -> int:
        """How many whole seconds this person must still wait (0 means they can go ahead).

        `now` is the current time in seconds; tests pass in a fake clock.
        """
        # Forget everyone whose cooldown is over.
        self._last_use = {pid: t for pid, t in self._last_use.items() if now - t < self.seconds}
        last = self._last_use.get(person_id)
        if last is None:
            return 0
        remaining = self.seconds - (now - last)
        return max(1, int(remaining + 0.999))  # round up, so we never say "0 more seconds"

    def record_use(self, person_id: int, now: float) -> None:
        """Note that this person just used the command."""
        self._last_use[person_id] = now


# ---------------------------------------------------------------------------
# Part 2: the Discord part
# ---------------------------------------------------------------------------

def data_is_stale(bot) -> bool:
    """True if Fauna's current price copy is older than the stale limit."""
    if bot.prices is None:
        return False  # no data at all is reported as "Failed lookup" instead
    return prices_module.is_stale(
        bot.prices.newest_timestamp, bot.now_utc(), bot.config["prices"]["stale_after_days"])


def card_to_embed(card: MatCard) -> discord.Embed:
    """Turn a MatCard into the plain card: a Discord embed with the numbers as text."""
    embed = discord.Embed(
        title=card.title, description=card.warning, colour=EMBED_COLOUR, timestamp=card.timestamp)
    for label, value in card.fields:
        embed.add_field(name=label, value=value, inline=True)
    embed.set_footer(text=card.footer)
    return embed


def picture_embed(card: MatCard) -> discord.Embed:
    """The embed around the picture: the stale notice (if any), one line of text, and the footer."""
    embed = discord.Embed(
        description="\n".join(filter(None, (card.warning, card.text_line))),
        colour=EMBED_COLOUR, timestamp=card.timestamp)
    embed.set_image(url=f"attachment://{PICTURE_NAME}")
    embed.set_footer(text=card.footer)
    return embed


def setup(bot) -> None:
    """Register /mat with the bot. Called once at start-up by bot.py."""
    phrases = bot.config["phrases"]["mat"]
    cooldown = Cooldown(bot.config["cooldowns"]["mat"])
    one_at_a_time = asyncio.Lock()  # drawing takes memory, so pictures are drawn one by one
    market_choices = [app_commands.Choice(name=code, value=code) for code in EXCHANGES]

    @app_commands.command(name="mat", description=phrases["description"])
    @app_commands.describe(ticker=phrases["ticker_description"], market=phrases["market_description"])
    @app_commands.choices(market=market_choices)
    async def mat(interaction: discord.Interaction, ticker: str,
                  market: app_commands.Choice[str] | None = None):
        """Runs when someone uses /mat."""
        if not feature_enabled(bot.state, "mat"):
            await interaction.response.send_message(
                bot.config["phrases"]["common"]["disabled"], ephemeral=True)
            return
        now = bot.clock_seconds()
        wait = cooldown.seconds_left(interaction.user.id, now)
        if wait:
            # Ephemeral: only the person who ran the command sees this.
            await interaction.response.send_message(
                phrases["cooldown"].format(seconds=wait), ephemeral=True)
            return
        cooldown.record_use(interaction.user.id, now)

        reply = build_mat_reply(
            ticker, market.value if market else None,
            bot.prices, bot.materials, data_is_stale(bot), bot.config)
        if isinstance(reply, MatProblem):
            # A failure is only useful to the person who typed the command, so only they see it.
            await interaction.response.send_message(reply.text, ephemeral=True)
            return
        if reply.picture is None:  # no trades on this market
            await interaction.response.send_message(embed=card_to_embed(reply))
            return

        # Discord wants an answer within 3 seconds and drawing may take longer on a slow computer, so
        # first show "thinking" (public, like the reply). The reply then replaces it.
        await interaction.response.defer(thinking=True)
        try:
            async with one_at_a_time:
                # In a separate thread, so the rest of Fauna keeps running meanwhile.
                png = await asyncio.to_thread(matcard.draw_card, reply.picture)
            await interaction.followup.send(
                embed=picture_embed(reply), file=discord.File(io.BytesIO(png), PICTURE_NAME))
        except Exception as error:
            # A problem with the picture must never stop /mat from answering.
            log.error("The /mat picture could not be made or sent, so the plain card is "
                      "sent instead: %s", error or type(error).__name__)
            await interaction.followup.send(embed=card_to_embed(reply))

    @mat.autocomplete("ticker")
    async def ticker_suggestions(interaction: discord.Interaction, current: str):
        """Runs as someone types in the ticker box. No cooldown, and no price lookup (fast).

        Gives nothing while /mat is switched off.
        """
        if not feature_enabled(bot.state, "mat"):
            return []
        return [app_commands.Choice(name=label, value=ticker)
                for label, ticker in suggest_tickers(current, bot.materials)]

    bot.tree.add_command(mat, guild=bot.guild)
