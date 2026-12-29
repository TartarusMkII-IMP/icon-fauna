"""Tests for the /mat picture: strip lengths and colours, text that fits, and the finished PNG."""

import io
import random
from dataclasses import replace
from pathlib import Path

import pytest
from PIL import Image

from fauna import matcard
from fauna.config import EXCHANGES
from fauna.matcard import (
    BOLD, FONTS, SEMI_BOLD, STRIP_ORDER, CardData, bar_start, chip_width, draw_card, fit,
    name_room, strip_lengths, strip_style, text_width,
)
from fauna.names import load_materials

MATERIALS = load_materials(Path(__file__).resolve().parent.parent / "data" / "materials.csv")
RAT = CardData(
    name="Basic Rations", category="Consumables (Basic)", ticker="RAT", market="IC1",
    numbers=[("7-DAY AVG PRICE", "229.88", ""), ("7-DAY VOLUME", "572,769", ""),
             ("EST. DAILY VOLUME", "81,824.14", "10%:  8,182.41")],
    strips_label="7-DAY AVG PRICE BY EXCHANGE",
    prices={"AI1": 240.25, "CI1": 225.86, "IC1": 229.88, "NC1": 235.59, "CI2": None, "NC2": 220.51},
    no_trades="no trades",
)


def picture(data=RAT, pattern=1):
    return Image.open(io.BytesIO(draw_card(data, pattern)))


# --- Where the strips start and how long they are ----------------------------

def test_strip_order_has_every_exchange_with_the_far_ones_last():
    assert STRIP_ORDER == ("AI1", "CI1", "IC1", "NC1", "CI2", "NC2")
    assert set(STRIP_ORDER) == set(EXCHANGES)


def test_strips_start_a_little_below_the_cheapest_price():
    assert bar_start([100, 200]) == pytest.approx(60)    # 40% of the gap below the cheapest
    assert bar_start([100, 1000]) == 0                    # never below zero


def test_prices_close_together_do_not_look_far_apart():
    """A gap of 0.1% counts as 5%, so both strips are nearly the same length."""
    lengths = strip_lengths({"IC1": 1000, "NC1": 999})
    assert lengths["IC1"] == 1 and lengths["NC1"] > .9


@pytest.mark.parametrize("prices", [
    {"IC1": 5, "NC1": 5}, {"IC1": 5, "NC1": None}, {"IC1": 0, "NC1": 0}])
def test_equal_prices_or_only_one_fill_the_strip(prices):
    assert all(length in (1, None) for length in strip_lengths(prices).values())
    assert strip_lengths(prices)["IC1"] == 1


def test_no_trades_is_never_a_length():
    assert strip_lengths({"IC1": 5, "NC1": None})["NC1"] is None
    assert strip_lengths({"IC1": None}) == {"IC1": None}


# --- Colours -----------------------------------------------------------------

def is_gold(pixel):
    red, green, blue = pixel[:3]
    return red > 90 and red > blue * 2


def gold_pixels(image):
    """How many of the pixels in the area of the strips are gold."""
    area = image.convert("RGB").crop((140, 354, 970, 552)).reduce(4)
    return sum(is_gold(area.getpixel((x, y)))
               for x in range(area.width) for y in range(area.height))


@pytest.mark.parametrize("market", EXCHANGES)
def test_gold_only_when_ic1_is_asked_for(market):
    data = replace(RAT, market=market, prices={code: 100 + i for i, code in enumerate(EXCHANGES)})
    styles = [strip_style(code, market) for code in STRIP_ORDER]
    wanted = "gold" if market == "IC1" else "cyan"
    assert styles.count(wanted) == 1 and styles.count("plain") == 5
    assert (gold_pixels(picture(data)) > 0) == (market == "IC1")


# --- Text that fits ----------------------------------------------------------

def test_every_item_name_and_category_fits():
    for item in MATERIALS.values():
        data = replace(RAT, name=item.readable_name, category=item.category, ticker=item.ticker)
        room = name_room(data)
        for words, weight, size in ((data.name, BOLD, 62), (data.category.upper(), SEMI_BOLD, 24)):
            fitted = fit(words, weight, size, room)
            assert text_width(words, weight, fitted) <= room and fitted >= 20
        assert matcard.SIDE + room < matcard.WIDTH - 100 - chip_width(data)  # left of the box


@pytest.mark.parametrize("words, room, size", [("123,456,789.00", 320, 50), ("12,345,678.00", 160, 34)])
def test_huge_numbers_fit(words, room, size):
    fitted = fit(words, BOLD, size, room)
    assert text_width(words, BOLD, fitted) <= room and fitted >= 15


# --- The finished picture ----------------------------------------------------

def test_size_and_clear_corners():
    image = picture()
    assert (image.format, image.size, image.mode) == ("PNG", (1200, 600), "RGBA")
    for corner in ((0, 0), (1199, 0), (0, 599), (1199, 599), (18, 18)):
        assert image.getpixel(corner)[3] == 0
    assert image.getpixel((600, 300))[3] == 255


def test_tiles_are_random_unless_a_pattern_is_given():
    assert draw_card(RAT, 7) == draw_card(RAT, 7)
    assert draw_card(RAT, 7) != draw_card(RAT, 8)
    assert draw_card(RAT) != draw_card(RAT)


def test_banner_tiles_are_green_and_gold_not_cyan():
    """Look at the bare banner, before any text or lines are drawn on it."""
    banner = matcard.draw_background(0, 7).convert("RGB")
    right_half = banner.crop((1200, 0, 2400, 2 * matcard.BANNER))  # where the tiles are not darkened
    bright = [colour for _, colour in right_half.getcolors(1_000_000) if max(colour) > 120]
    assert any(red > green > 2 * blue for red, green, blue in bright)  # gold
    assert any(green > 1.5 * red for red, green, blue in bright)       # green
    assert not any(blue > .9 * green for red, green, blue in bright)   # cyan


def average(image, box):
    """The average colour of a part of a picture."""
    return image.convert("RGB").crop(box).resize((1, 1), Image.BOX).getpixel((0, 0))


@pytest.mark.parametrize("pattern", range(5))
def test_blue_light_rises_from_the_bottom(pattern):
    """Between the strips and the prices there are no words, so only the light shows there."""
    image = picture(pattern=pattern)
    bottom, top = average(image, (200, 556, 960, 580)), average(image, (985, 182, 1140, 196))
    assert bottom[2] > bottom[1] > bottom[0]    # blue
    assert bottom[2] > 2 * top[2]               # and much brighter than near the banner


def test_the_light_is_different_on_every_card():
    lights = {matcard.make_light(random.Random(seed)).tobytes() for seed in range(5)}
    assert len(lights) == 5


@pytest.mark.parametrize("seed", range(10))
def test_streaks_and_sparks_stay_away_from_the_numbers(seed):
    """Without light there are no specks, so anything left on a black picture is a streak or spark."""
    dark = Image.new("L", (matcard.WIDTH // matcard.SOFT, matcard.HEIGHT // matcard.SOFT))
    black = Image.new("RGB", (matcard.WIDTH, matcard.HEIGHT))
    left, top, right, _ = matcard.add_noise(black, dark, random.Random(seed)).getbbox()
    assert left > 130 and top > 340 and right < 980


@pytest.mark.parametrize("pattern", range(10))
def test_the_faintest_words_stay_readable(pattern):
    """The bottom right "no trades" is the hardest to read. 4.5 is the usual minimum for contrast."""
    def brightness(pixel):
        parts = [value / 255 for value in pixel]
        parts = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in parts]
        return .2126 * parts[0] + .7152 * parts[1] + .0722 * parts[2]

    data = replace(RAT, prices=RAT.prices | {"NC2": None})
    words = picture(data, pattern).convert("RGB").crop((1040, 528, 1146, 552))
    levels = sorted(brightness(words.getpixel((x, y)))
                    for x in range(words.width) for y in range(words.height))
    letters, behind = levels[int(len(levels) * .95)], levels[int(len(levels) * .35)]
    assert (letters + .05) / (behind + .05) > 4.5


def test_unusual_items_can_be_drawn():
    """No category, only one known price, the longest name, and prices in the millions."""
    longest = max((item.readable_name for item in MATERIALS.values()), key=len)
    data = replace(RAT, name=longest, category="", prices={"IC1": 12_345_678.0})
    assert picture(data).size == (1200, 600)


def test_fonts_ship_with_their_licence():
    assert (FONTS / BOLD).exists() and (FONTS / SEMI_BOLD).exists()
    assert "SIL Open Font License" in (FONTS / "OFL.txt").read_text(encoding="utf-8")
