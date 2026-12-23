"""Tests for /mat: what it answers, failure messages and the cooldown. No Discord needed.

The picture itself is tested in test_matcard.py.
"""

import pytest

from tests.conftest import FIXTURES
from fauna.config import load_config
from fauna.features.mat import (
    Cooldown, MatCard, MatProblem, build_mat_reply, card_to_embed, format_number,
)
from fauna.names import load_materials
from fauna.prices import parse_prices

PRICES = parse_prices((FIXTURES / "sample_all.json").read_bytes())
MATERIALS = load_materials(FIXTURES / "sample_materials.csv")


@pytest.fixture
def config(example_config_path):
    return load_config(example_config_path)


def reply(config, ticker, market=None, stale=False, prices=PRICES):
    return build_mat_reply(ticker, market, prices, MATERIALS, stale, config)


def test_item_with_trades_default_market_ic1(config):
    card = reply(config, "rat")
    assert isinstance(card, MatCard)
    assert card.title == "Basic Rations (RAT) · IC1"
    assert card.fields == [
        ("7-day average price (VWAP)", "229.88"),
        ("7-day volume", "572,769"),
        ("Estimated daily volume", "81,824.14"),
        ("10%", "8,182.41"),
    ]
    assert card.warning is None


def test_other_market(config):
    card = reply(config, "RAT", "nc1")
    assert card.title == "Basic Rations (RAT) · NC1"
    assert card.fields[0] == ("7-day average price (VWAP)", "235.59")


def test_whole_number_daily_volume_still_shows_decimals(config):
    """DW's daily volume is the whole number 172029 in the file; it shows as 172,029.00."""
    assert reply(config, "dw").fields[2] == ("Estimated daily volume", "172,029.00")


def test_item_without_trades(config):
    card = reply(config, "aar", "ci1")
    assert card.title == "Antenna Array (AAR) · CI1"
    assert card.fields[0][0] == "No trades in 7d"
    assert len(card.fields) == 1


def test_unknown_ticker(config):
    assert reply(config, "zzz") == MatProblem("Unknown ticker. Please try again.")


def test_known_ticker_missing_on_that_market(config):
    assert reply(config, "rat", "ci2") == MatProblem("Failed lookup: no entry for RAT.CI2.")


def test_ticker_in_names_but_not_in_prices(config):
    """Like CMK in the real data: listed in materials.csv but with no price entries."""
    assert reply(config, "h2o", "ic1") == MatProblem("Failed lookup: no entry for H2O.IC1.")


def test_ticker_in_prices_but_not_in_names_uses_bare_ticker(config):
    data = parse_prices(b'[{"MaterialTicker":"NEW","ExchangeCode":"IC1","FullTicker":"NEW.IC1",'
                        b'"VWAP7D":5,"Traded7D":7,"AverageTraded7D":1,'
                        b'"Timestamp":"2026-12-06T07:01:10.529Z"}]')
    assert reply(config, "new", prices=data).title == "NEW (NEW) · IC1"


def test_no_price_data_yet(config):
    assert reply(config, "rat", prices=None) == MatProblem(
        "Failed lookup: price data has not been downloaded yet.")


def test_stale_warning(config):
    card = reply(config, "rat", stale=True)
    assert card.warning == ("⚠ Notice: this price data is more than 2 days old "
                            "and may be out of date.")
    assert reply(config, "rat", stale=False).warning is None


def test_footer_and_time(config):
    card = reply(config, "rat")
    assert card.footer == "Data updated via refined-prices"
    assert card.timestamp.isoformat() == "2026-12-06T07:01:10.605000+00:00"


def test_embed_is_built(config):
    embed = card_to_embed(reply(config, "rat", stale=True))
    assert embed.title == "Basic Rations (RAT) · IC1"
    assert embed.footer.text == "Data updated via refined-prices"
    assert embed.timestamp is not None  # Discord shows it in each reader's local time
    assert len(embed.fields) == 4
    assert embed.description.startswith("⚠")


def test_format_number():
    assert format_number(572769) == "572,769"
    assert format_number(229.88) == "229.88"
    assert format_number(0.5) == "0.50"


# --- Cooldown (with a fake clock: `now` is just a number of seconds) ---------

def test_cooldown_20_seconds_per_person():
    cooldown = Cooldown(20)
    assert cooldown.seconds_left(1, now=100) == 0
    cooldown.record_use(1, now=100)
    assert cooldown.seconds_left(1, now=108) == 12   # "Please wait 12 more seconds"
    assert cooldown.seconds_left(1, now=119.5) == 1  # never "0 more seconds"
    assert cooldown.seconds_left(1, now=120) == 0
    assert cooldown.seconds_left(2, now=108) == 0    # someone else is not affected


def test_cooldown_forgets_people_once_their_time_is_up():
    cooldown = Cooldown(20)
    cooldown.record_use(1, now=0)
    cooldown.seconds_left(2, now=50)
    assert cooldown._last_use == {}


def test_too_soon_message(config):
    text = config["phrases"]["mat"]["cooldown"].format(seconds=12)
    assert text == "Please wait 12 more seconds before using /mat again."



# --- Ticker autocomplete (suggestions while typing) -----------------------------

import asyncio
import json
import time
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace

import discord
from discord import app_commands

from fauna.bot import FaunaBot
from fauna.features.mat import suggest_tickers
from fauna.state import DEFAULT_STATE

# The real item list (370 items), so the tests match what members will see.
REAL_MATERIALS = load_materials(Path(__file__).resolve().parent.parent / "data" / "materials.csv")


def tickers(text):
    return [ticker for _, ticker in suggest_tickers(text, REAL_MATERIALS)]


def test_suggestion_label_and_value():
    assert suggest_tickers("rat", REAL_MATERIALS)[0] == ("RAT - Basic Rations", "RAT")


def test_exact_ticker_comes_first():
    assert tickers("rat")[0] == "RAT"


def test_rat_comes_before_names_containing_rat():
    found = tickers("rat")
    assert "BLE" in found          # Desatu-RAT-ion Agent
    assert found.index("RAT") < found.index("BLE")


def test_search_by_name():
    assert "RAT" in tickers("rations")


def test_group_order_tickers_then_name_starts_then_name_contains():
    """'dr': tickers starting DR, then names starting 'Dr' (Drone Operations Unit), then names
    containing 'dr' anywhere (e.g. Large Ship-Repair Drone Operations Unit, RDL)."""
    found = tickers("dr")
    ticker_starts = [t for t in found if t.startswith("DR")]
    assert found[:len(ticker_starts)] == sorted(ticker_starts)
    assert found.index("DOU") > len(ticker_starts) - 1
    assert found.index("DOU") < found.index("RDL")


def test_alphabetical_within_a_group():
    found = tickers("r")
    ticker_starts = [t for t in found if t.startswith("R")]
    assert ticker_starts == sorted(ticker_starts)


def test_never_more_than_25():
    assert len(tickers("a")) == 25
    assert all(len(tickers(letter)) <= 25 for letter in "abcdefghijklmnopqrstuvwxyz")


def test_capitals_ignored():
    assert tickers("RaT") == tickers("rat") == tickers("RAT")


def test_no_duplicates():
    for text in ("a", "rat", "drone", "e"):
        found = tickers(text)
        assert len(found) == len(set(found))


def test_empty_box_suggests_nothing():
    assert tickers("") == []
    assert tickers("   ") == []


def test_no_match_gives_empty_list():
    assert tickers("qqqqzzzz") == []


def test_labels_fit_discord_limit():
    for letter in "abcdefghijklmnopqrstuvwxyz":
        for label, value in suggest_tickers(letter, REAL_MATERIALS):
            assert len(label) <= 100 and len(value) <= 100


def test_fast_enough():
    """Discord allows 3 seconds; searching all 370 items should take a tiny fraction of that."""
    start = time.perf_counter()
    for letter in "abcdefghijklmnopqrstuvwxyz":
        suggest_tickers(letter, REAL_MATERIALS)
    assert (time.perf_counter() - start) / 26 < 0.1


@pytest.fixture
def bot(config, tmp_path):
    state = {**DEFAULT_STATE, "features": {}, "alerts": {}}
    return FaunaBot(config, REAL_MATERIALS, PRICES, state,
                    {"prices": tmp_path / "p.json", "state": tmp_path / "s.json"})


def run_autocomplete(bot, text):
    """Call the /mat ticker box's autocomplete the way Discord would, with a fake interaction."""
    command = bot.tree.get_command("mat", guild=bot.guild)
    callback = command._params["ticker"].autocomplete
    interaction = SimpleNamespace(user=SimpleNamespace(id=1))
    return asyncio.run(callback(interaction, text))


def test_autocomplete_through_the_bot(bot):
    choices = run_autocomplete(bot, "rat")
    assert isinstance(choices[0], app_commands.Choice)
    assert (choices[0].name, choices[0].value) == ("RAT - Basic Rations", "RAT")


def test_autocomplete_does_not_use_the_mat_cooldown(bot):
    """Many suggestions in a row all work (typing sends one request per letter)."""
    for text in ("r", "ra", "rat", "rati", "ratio"):
        assert run_autocomplete(bot, text) is not None
    assert run_autocomplete(bot, "rat")


def test_autocomplete_gives_nothing_while_mat_is_off(bot):
    bot.state["features"]["mat"] = False
    assert run_autocomplete(bot, "rat") == []


# --- Who sees the reply (1.2) ------------------------------------------------

def run_mat(bot, ticker, market=None, refuse_files=False):
    """Run /mat the way Discord would. Returns the text, the embed, the attached file, whether it was
    private, and whether "thinking" was shown first (None if not, else whether that was private)."""
    sent, thinking = [], []

    async def send(text=None, embed=None, file=None, ephemeral=False):
        if file and refuse_files:
            raise discord.Forbidden(SimpleNamespace(status=403, reason="x"), "Missing Permissions")
        sent.append(SimpleNamespace(text=text, embed=embed, file=file, ephemeral=ephemeral,
                                    thinking=thinking[0] if thinking else None))

    async def defer(ephemeral=False, thinking=False, shown=thinking):
        shown.append(ephemeral)

    interaction = SimpleNamespace(user=SimpleNamespace(id=1),
                                  response=SimpleNamespace(send_message=send, defer=defer),
                                  followup=SimpleNamespace(send=send))
    command = bot.tree.get_command("mat", guild=bot.guild)
    choice = app_commands.Choice(name=market, value=market) if market else None
    asyncio.run(command.callback(interaction, ticker, choice))
    assert len(sent) == 1
    return sent[0]


@pytest.mark.parametrize("ticker, market, has_prices, text", [
    ("zzz", None, True, "Unknown ticker. Please try again."),
    ("rat", "CI2", True, "Failed lookup: no entry for RAT.CI2."),
    ("rat", None, False, "Failed lookup: price data has not been downloaded yet."),
])
def test_failure_messages_are_private(bot, ticker, market, has_prices, text):
    if not has_prices:
        bot.prices = None
    reply = run_mat(bot, ticker, market)
    assert reply.text == text
    assert reply.ephemeral is True and reply.thinking is None


def test_price_card_is_public(bot):
    reply = run_mat(bot, "rat")
    assert reply.ephemeral is False and reply.thinking is False


def test_no_trades_card_is_public(bot):
    """"No trades in 7d" is a real answer, not a failure, so everyone sees it."""
    reply = run_mat(bot, "aar", "CI1")
    assert reply.embed.fields[0].name == "No trades in 7d"
    assert reply.ephemeral is False and reply.file is None


# --- The reply with a picture (1.3) ------------------------------------------

LINE = "RAT.IC1 | 7d avg. - 229.88 | 10% d.vol. - 8,182.41"


def test_text_line(config):
    assert reply(config, "rat").text_line == LINE
    config["prices"]["target_share"] = 0.125
    assert reply(config, "rat").text_line == "RAT.IC1 | 7d avg. - 229.88 | 12.5% d.vol. - 10,228.02"


def test_reply_has_the_picture_and_none_of_the_old_fields(bot):
    answer = run_mat(bot, "rat")
    embed = answer.embed
    assert answer.file.fp.read(8) == b"\x89PNG\r\n\x1a\n"
    assert embed.image.url == f"attachment://{answer.file.filename}"
    assert embed.title is None and embed.fields == []
    assert embed.footer.text == "Data updated via refined-prices" and embed.timestamp is not None


def test_stale_warning_is_above_the_line(bot):
    """The sample prices are from 2026-12-06, so a later "now" makes them stale."""
    newest = PRICES.newest_timestamp
    bot.now_utc = lambda: newest + timedelta(days=3)
    warning, line = run_mat(bot, "rat").embed.description.split("\n")
    assert warning.startswith("⚠ Notice") and line == LINE
    bot.now_utc = lambda: newest
    assert run_mat_again(bot).embed.description == LINE


def run_mat_again(bot):
    """Run /mat rat once more, as if the cooldown had passed."""
    later = time.monotonic() + 60
    bot.clock_seconds = lambda: later
    return run_mat(bot, "rat")


def test_what_the_picture_shows(config):
    data = reply(config, "rat", "nc1").picture
    assert (data.name, data.category, data.ticker, data.market) == (
        "Basic Rations", MATERIALS["RAT"].category, "RAT", "NC1")
    assert [label for label, _, _ in data.numbers] == [
        "7-DAY AVG PRICE", "7-DAY VOLUME", "EST. DAILY VOLUME"]
    assert data.numbers[0][1:] == ("235.59", "")
    assert data.numbers[2][2].startswith("10%:  ")
    assert data.prices["IC1"] == 229.88


def test_exchanges_without_trades_or_entry_have_no_price(config):
    """Empty values, a volume of 0 and a missing entry all mean "no trades", never a price of 0."""
    def entry(market, price, volume):
        return {"MaterialTicker": "RAT", "ExchangeCode": market, "FullTicker": f"RAT.{market}",
                "VWAP7D": price, "Traded7D": volume,
                "AverageTraded7D": None if volume is None else volume / 7, "Timestamp": None}
    data = parse_prices(json.dumps(
        [entry("IC1", 5, 7), entry("NC1", None, None), entry("CI1", 4, 0)]).encode())
    picture = reply(config, "rat", prices=data).picture
    assert picture.prices == {
        "IC1": 5.0, "NC1": None, "CI1": None, "AI1": None, "CI2": None, "NC2": None}
    assert picture.numbers[0][1] == "5.00"


def test_item_not_in_the_name_list_has_no_category(config):
    data = parse_prices(b'[{"MaterialTicker":"NEW","ExchangeCode":"IC1","FullTicker":"NEW.IC1",'
                        b'"VWAP7D":5,"Traded7D":7,"AverageTraded7D":1,"Timestamp":null}]')
    picture = reply(config, "new", prices=data).picture
    assert (picture.name, picture.category) == ("NEW", "")


def test_drawing_error_gives_the_plain_card(bot, monkeypatch, caplog):
    def broken(data):
        raise OSError("font file missing")
    monkeypatch.setattr("fauna.matcard.draw_card", broken)
    answer = run_mat(bot, "rat")
    assert answer.embed.title == "Basic Rations (RAT) · IC1" and len(answer.embed.fields) == 4
    assert answer.file is None and answer.ephemeral is False
    assert "font file missing" in caplog.text


def test_picture_that_discord_refuses_gives_the_plain_card(bot, caplog):
    """For example when Fauna may not attach files."""
    answer = run_mat(bot, "rat", refuse_files=True)
    assert len(answer.embed.fields) == 4 and answer.file is None
    assert "Missing Permissions" in caplog.text
