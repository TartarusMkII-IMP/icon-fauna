"""Tests for /mat: the reply card, failure messages and the cooldown. No Discord needed."""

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


def reply(config, ticker, market=None, status="healthy", prices=PRICES):
    return build_mat_reply(ticker, market, prices, MATERIALS, status, config)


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
    card = reply(config, "rat", status="stale")
    assert card.warning == ("⚠ Notice: this price data is more than 2 days old "
                            "and may be out of date.")
    assert reply(config, "rat", status="failed").warning is None


def test_footer_and_time(config):
    card = reply(config, "rat")
    assert card.footer == "Data updated via refined-prices"
    assert card.timestamp.isoformat() == "2026-12-06T07:01:10.605000+00:00"


def test_embed_is_built(config):
    embed = card_to_embed(reply(config, "rat", status="stale"))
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
