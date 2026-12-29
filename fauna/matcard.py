"""Draws the picture that /mat answers with. It knows nothing about Discord.

draw_card() takes plain values (see CardData) and returns a finished PNG as bytes. Everything is
drawn with the Pillow package from plain shapes, plus the lettering in fauna/fonts/. Nothing is saved
to disk.

How the picture is made: everything is drawn at double size and shrunk at the end, so that the edges
are smooth. Positions in this file are in the final size (1200 x 600); big() doubles them.
"""

import io
import math
import random
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

WIDTH, HEIGHT, SCALE = 1200, 600, 2  # the final size, and how much bigger we draw before shrinking
EDGE = 14        # clear margin around the card, room for the split colours
SIDE = 56        # where text starts, and how far from the right side it ends
BANNER = 176     # where the banner ends

# The price strips, top to bottom. The two far-away, rarely used exchanges go last.
STRIP_ORDER = ("AI1", "CI1", "IC1", "NC1", "CI2", "NC2")
# ICON's home exchange: the only one that gets the gold strip with the ear of wheat.
HOME = "IC1"
STRIP_LEFT, STRIP_RIGHT = 140, WIDTH - 230

BOLD, SEMI_BOLD = "ChakraPetch-Bold.ttf", "ChakraPetch-SemiBold.ttf"
# Only the lettering that comes with Fauna is used, never a font installed on the computer.
FONTS = Path(__file__).parent / "fonts"
SMALLEST_TEXT = 6

# Colours, as red, green and blue.
MINT, GREEN, CYAN = (226, 255, 240), (61, 220, 132), (84, 232, 240)
DIM, GOLD, PALE_GOLD = (150, 205, 185), (255, 200, 72), (255, 232, 160)
CATEGORY, STRAW = (176, 230, 210), (255, 214, 110)

# The hologram light that rises from the bottom. It is blurry, so it is worked out at a quarter of the
# final size, which is much faster. To make it brighter or dimmer, change the three strengths together.
SOFT = 4
DEEP_BLUE, PALE_BLUE = (14, 92, 255), (70, 185, 255)  # where the light is faint, and where it is bright
GLOW_BEHIND = .528  # strength of the light behind the words and strips
GLOW_OVER = .056    # strength of the thin haze over everything
GRAIN = 27          # strength of the specks of noise
STREAKS, SPARKS = 5, 45  # how many faint lines, and how many tiny dots of light


@dataclass
class CardData:
    """Everything the picture shows. Numbers in text form are shown exactly as given."""

    name: str          # e.g. "Basic Rations"
    category: str      # e.g. "Consumables (Basic)", or "" if there is none
    ticker: str        # e.g. "RAT"
    market: str        # the exchange asked for, e.g. "IC1"
    numbers: list[tuple[str, str, str]]  # three of (label, number, small line under it or "")
    strips_label: str  # the heading above the price strips
    prices: dict[str, float | None]      # price per exchange; None means it had no trades
    no_trades: str     # what an exchange without trades says


# ---------------------------------------------------------------------------
# Working things out
# ---------------------------------------------------------------------------

def bar_start(prices: list[float]) -> float:
    """The price at which the strips begin, worked out from this item's own prices.

    The gap between the cheapest and dearest exchange decides the zoom, so the shortest strip is
    always easy to see. Very small gaps count as 5%, so a tiny difference never looks huge.
    """
    top, bottom = max(prices), min(prices)
    spread = max(top - bottom, top * .05)
    return max(0, bottom - spread * .4)


def strip_lengths(prices: dict[str, float | None]) -> dict[str, float | None]:
    """How much of its strip each exchange fills: 1 for the dearest, None if it had no trades."""
    known = [price for price in prices.values() if price is not None]
    if not known:
        return {code: None for code in prices}
    start, top = bar_start(known), max(known)
    return {code: None if price is None else (price - start) / (top - start) if top > start else 1
            for code, price in prices.items()}


def strip_style(code: str, market: str) -> str:
    """How a strip looks: "gold" or "cyan" for the exchange asked for, "plain" for the others."""
    if code != market:
        return "plain"
    return "gold" if code == HOME else "cyan"


@lru_cache(maxsize=256)
def load_font(weight: str, size: float) -> ImageFont.FreeTypeFont:
    """Load the lettering at the drawing scale. Loaded ones are remembered, which saves time."""
    return ImageFont.truetype(str(FONTS / weight), int(size * SCALE))


def text_width(words: str, weight: str, size: float) -> float:
    """How wide some words will be on the finished card."""
    return load_font(weight, size).getlength(words) / SCALE


def fit(words: str, weight: str, size: float, room: float) -> float:
    """The biggest lettering, up to `size`, that fits in the room there is."""
    while size > SMALLEST_TEXT and text_width(words, weight, size) > room:
        size -= 1
    return size


def chip_width(data: CardData) -> float:
    """How wide the ticker in the box on the right of the banner is."""
    return text_width(f"{data.ticker}.{data.market}", BOLD, 40)


def name_room(data: CardData) -> float:
    """How much room the name and category have, left of the ticker box."""
    return WIDTH - chip_width(data) - 210


def mix(a, b, t: float) -> tuple:
    """Blend two colours: t=0 gives a, t=1 gives b."""
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def big(box) -> list[float]:
    """Turn positions on the finished card into positions on the double-size drawing."""
    return [value * SCALE for value in box]


# ---------------------------------------------------------------------------
# Drawing the parts
# ---------------------------------------------------------------------------

def draw_background(name_end: float, pattern) -> Image.Image:
    """The empty card: a dark body, and a banner of green and gold diamond tiles on top.

    name_end: where the name ends. The dark fade over the tiles reaches as far as the name does.
    pattern: see draw_card()
    """
    dice = random.Random(pattern)  # our own dice, so nothing else in Fauna is affected
    width, height, banner_height = WIDTH * SCALE, HEIGHT * SCALE, BANNER * SCALE
    img = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(img)
    for y in range(height):
        draw.line((0, y, width, y), fill=mix((3, 34, 31), (1, 17, 18), y / height))

    ground = (3, 50, 44)
    # Each tile takes one of these at random: two chances of green, one of a cooler green, one of gold.
    tile_colours = (GREEN, GREEN, mix(GREEN, CYAN, .15), mix(GREEN, GOLD, .9))
    banner = Image.new("RGB", (width, banner_height), ground)
    draw = ImageDraw.Draw(banner)
    # The tiles sit on the edges of a grid of triangles, so six meeting at a corner make a flower.
    # Each tile is a diamond, drawn a little small (.86) to leave a gap around it.
    side, root3 = 54 * SCALE, math.sqrt(3)
    for row in range(-1, 6):
        for column in range(-1, 25):
            px, py = (column + (row % 2) / 2) * side, row * side * root3 / 2 + 8 * SCALE
            chance = dice.choice((0.3, 0.6, 0.95))  # some corners are full, others nearly empty
            for direction in range(3):
                if dice.random() > chance:
                    continue
                angle = math.radians(60 * direction)
                qx, qy = px + side * math.cos(angle), py + side * math.sin(angle)
                mx, my = (px + qx) / 2, (py + qy) / 2
                sx = -math.sin(angle) * side / (2 * root3)
                sy = math.cos(angle) * side / (2 * root3)
                corners = [(px, py), (mx + sx, my + sy), (qx, qy), (mx - sx, my - sy)]
                corners = [(mx + (x - mx) * .86, my + (y - my) * .86) for x, y in corners]
                hue = dice.choice(tile_colours)
                draw.polygon(corners, fill=mix(ground, hue, dice.uniform(.6, .95)))

    # Darken the left side of the banner so the name stays easy to read.
    fade_start = max(330, name_end - 60)
    veil = Image.new("L", (WIDTH, 1))
    for x in range(WIDTH):
        t = max(0, min(1, (x - fade_start) / 330))
        veil.putpixel((x, 0), int(222 * (1 - t * t * (3 - 2 * t)) + 26))
    dark = Image.new("RGB", banner.size, (1, 26, 24))
    img.paste(Image.composite(dark, banner, veil.resize(banner.size)), (0, 0))
    return img.convert("RGBA")


def fade_up(brightness) -> Image.Image:
    """A soft-size layer whose brightness depends only on the height.

    brightness: a function that gets the height (0 = top, 1 = bottom) and gives 0 to 255.
    """
    width, height = WIDTH // SOFT, HEIGHT // SOFT
    column = Image.new("L", (1, height))
    for y in range(height):
        column.putpixel((0, y), max(0, min(255, int(brightness(y / height)))))
    return column.resize((width, height))


def make_light(dice: random.Random) -> Image.Image:
    """How bright the hologram light is at each point (0 to 255), at the soft size.

    As if a projector stood below the card: a glow along the bottom, and beams that fan out upwards.
    dice: decides the shape of the glow and where the beams go.
    """
    width, height = WIDTH // SOFT, HEIGHT // SOFT
    size = (width, height)
    # The glow: a few soft hills of light at random places, on top of an even wash.
    hills = Image.new("L", size)
    ImageDraw.Draw(hills).rectangle((0, height - 12, width, height), fill=150)
    for _ in range(dice.randint(4, 6)):
        x, rx, ry = dice.uniform(0, width), dice.uniform(28, 75), dice.uniform(28, 85)
        hill = Image.new("L", size)
        ImageDraw.Draw(hill).ellipse((x - rx, height - ry, x + rx, height + ry),
                                     fill=dice.randint(70, 150))
        hills = ImageChops.add(hills, hill)
    hills = hills.filter(ImageFilter.GaussianBlur(15)).point(lambda value: int(value * .6))
    light = ImageChops.add(hills, fade_up(lambda y: 170 * max(0, (y - .25) / .75) ** 2.2))

    # The beams: long thin triangles from one point below the card, fading out on the way up.
    start_x, start_y = width * dice.uniform(.3, .7), height * 1.55
    beams = Image.new("L", size)
    for _ in range(dice.randint(11, 16)):
        x, half = dice.uniform(-.35, 1.35) * width, dice.uniform(1.5, 11)
        beam = Image.new("L", size)
        ImageDraw.Draw(beam).polygon(
            [(start_x - 1, start_y), (x - half, 0), (x + half, 0), (start_x + 1, start_y)],
            fill=dice.randint(45, 150))
        beams = ImageChops.add(beams, beam)
    fade = fade_up(lambda y: 306 * max(0, (y - .27) / .73) ** 1.1)
    light = ImageChops.add(
        light, ImageChops.multiply(beams.filter(ImageFilter.GaussianBlur(1.3)), fade))

    # Soften the brightest spots, then dim the light behind words, so they stay easy to read.
    light = light.point(lambda value: int(235 * (1 - math.exp(-value / 130))))
    calm = Image.new("L", size, 255)
    draw = ImageDraw.Draw(calm)
    draw.rectangle((0, 84, 30, height), fill=105)       # the exchange codes
    draw.rectangle((250, 84, width, height), fill=105)  # the prices
    draw.rectangle((0, 0, width, 78), fill=150)         # the three numbers
    light = ImageChops.multiply(light, calm.filter(ImageFilter.GaussianBlur(9)))
    # A bright line along the very bottom, below the last words.
    return ImageChops.add(light, fade_up(lambda y: 150 * max(0, (y * 150 - 136) / 14) ** 1.2))


def shine(img, light, strength: float) -> Image.Image:
    """Add the hologram light to a picture of any size, in blue."""
    bands = [light.point([int(strength * value / 255 * (deep + (pale - deep) * value / 255))
                          for value in range(256)])
             for deep, pale in zip(DEEP_BLUE, PALE_BLUE)]
    blue = Image.merge("RGB", bands).resize(img.size, Image.BICUBIC)
    return ImageChops.screen(img.convert("RGB"), blue)


def add_noise(img, light, dice: random.Random) -> Image.Image:
    """Lay the hologram's noise over the final-size picture: specks, faint streaks and sparks.

    The specks only show where there is light. Streaks and sparks stay between the exchange codes and
    the prices, because a spark next to a number could be read as a decimal point.
    """
    # Specks of 2 x 2 pixels. Low random values are left out, so that there are gaps between them.
    specks = Image.frombytes("L", (WIDTH // 2, HEIGHT // 2), dice.randbytes(WIDTH * HEIGHT // 4))
    specks = specks.point([0 if value < 150 else GRAIN * (1 + (value - 150) // 36) // 3
                           for value in range(256)]).resize((WIDTH, HEIGHT), Image.NEAREST)
    where = light.resize((WIDTH, HEIGHT), Image.BICUBIC).point(lambda value: min(255, int(value * 1.7)))
    specks = ImageChops.multiply(specks, where)
    noise = Image.merge("RGB", [specks.point(lambda value, part=part: int(value * part))
                                for part in (.45, .8, 1)])
    draw = ImageDraw.Draw(noise)
    black, top, bottom = (0, 0, 0), 350, HEIGHT - 20
    for _ in range(STREAKS):
        y, length = dice.randint(top, bottom), dice.randint(60, 420)
        x = dice.randint(STRIP_LEFT, STRIP_RIGHT - length)
        draw.rectangle((x, y, x + length, y + 1), fill=mix(black, PALE_BLUE, dice.uniform(.12, .3)))
    for _ in range(SPARKS):  # most of them near the bottom
        y, radius = max(top, bottom - abs(dice.gauss(0, 120))), dice.choice((1, 1, 1.5, 2))
        x = dice.uniform(STRIP_LEFT, STRIP_RIGHT)
        draw.ellipse((x - radius, y - radius, x + radius, y + radius),
                     fill=mix(black, PALE_BLUE, dice.uniform(.3, .8)))
    return ImageChops.screen(img, noise)


def draw_text(img, x, y, words, weight, size, colour, anchor="ls") -> None:
    """Write words. `anchor` says which point of the words sits at x, y ("ls" = left end, on the line)."""
    ImageDraw.Draw(img).text((x * SCALE, y * SCALE), words, font=load_font(weight, size),
                             fill=colour, anchor=anchor)


def draw_box(img, box, radius, fill, outline=None, width=1) -> None:
    """Lay a see-through rounded box over the picture."""
    x0, y0, x1, y1 = big(box)
    left, top = int(x0), int(y0)
    layer = Image.new("RGBA", (math.ceil(x1) - left + 1, math.ceil(y1) - top + 1))
    ImageDraw.Draw(layer).rounded_rectangle(
        (x0 - left, y0 - top, x1 - left, y1 - top), radius * SCALE, fill=fill, outline=outline,
        width=width * SCALE)
    img.alpha_composite(layer, (left, top))


def draw_halo(img, box, colour) -> None:
    """A soft glow behind the strip of the exchange asked for."""
    layer = Image.new("RGBA", (WIDTH, HEIGHT))
    ImageDraw.Draw(layer).rounded_rectangle(box, 6, fill=colour + (150,))
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(5)).resize(img.size))


def draw_wheat_strip(img, box) -> None:
    """The home exchange's own strip: gold, with one long, straight ear of wheat along it."""
    x0, y0, x1, y1 = box
    w, h = max(1, int((x1 - x0) * SCALE)), int((y1 - y0) * SCALE)
    strip = Image.new("RGBA", (w, h))
    draw = ImageDraw.Draw(strip)
    for x in range(w):
        draw.line((x, 0, x, h), fill=mix((84, 54, 6), (190, 126, 18), x / w) + (255,))
    middle, scale = h / 2, 1.15

    def draw_grain(cx, cy, angle, length, wide, colour) -> None:
        """One pointed wheat grain."""
        c, s = math.cos(angle), math.sin(angle)
        shape = [(-.5, 0), (-.2, -.5), (.15, -.42), (.5, 0), (.15, .42), (-.2, .5)]
        draw.polygon([(cx + a * length * c - b * wide * s, cy + a * length * s + b * wide * c)
                      for a, b in shape], fill=colour)

    tip = w - h * .75  # where the last grain sits, just inside the end
    if tip > 0:
        draw.line((0, middle, tip, middle), fill=STRAW, width=max(2, int(h * .05)))
    # Pairs of grains all the way along, shrinking over the last few into the pointed tip.
    step = h * .36 * scale
    pairs = max(1, int((tip - h * .5) // step))
    for i in range(pairs):
        x = tip - (pairs - i) * step
        size = h * scale * min(1, .72 + (pairs - i) * .07)
        for side in (-1, 1):  # above and below the stalk
            draw_grain(x + size * .16, middle + side * size * .19, side * .5, size * .46, size * .2,
                       PALE_GOLD if side < 0 else GOLD)
            draw.line((x + size * .34, middle + side * size * .28,
                       x + size * .72, middle + side * size * .42),
                      fill=STRAW, width=max(1, int(h * .025)))
    draw_grain(tip + h * .1, middle, 0, h * .5 * scale, h * .2 * scale, PALE_GOLD)

    mask = Image.new("L", (w, h))
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), 5 * SCALE, fill=255)
    draw_halo(img, box, GOLD)
    img.paste(strip, (int(x0 * SCALE), int(y0 * SCALE)), mask)
    ImageDraw.Draw(img).rounded_rectangle(big(box), 5 * SCALE, outline=GOLD, width=SCALE)


def draw_banner_text(img, data: CardData) -> None:
    """The name, the category under it, and the ticker and exchange in a box on the right."""
    room, chip = name_room(data), chip_width(data)
    category = data.category.upper()
    ImageDraw.Draw(img).line(big((0, BANNER, WIDTH, BANNER)), fill=CYAN, width=2 * SCALE)
    draw_text(img, SIDE, 100, data.name, BOLD, fit(data.name, BOLD, 62, room), MINT)
    draw_text(img, SIDE + 2, 142, category, SEMI_BOLD, fit(category, SEMI_BOLD, 24, room), CATEGORY)
    draw_box(img, (WIDTH - 100 - chip, 62, WIDTH - SIDE, 126), 12, (1, 34, 34, 240), CYAN, 2)
    draw_text(img, WIDTH - 78 - chip, 108, f"{data.ticker}.{data.market}", BOLD, 40, CYAN)


def draw_numbers(img, data: CardData) -> None:
    """The three numbers, side by side with a thin line between them."""
    for i, (label, value, note) in enumerate(data.numbers):
        x = SIDE + i * (WIDTH - 2 * SIDE) / 3
        if i:
            ImageDraw.Draw(img).line(big((x - 4, 200, x - 4, 300)), fill=(24, 104, 88), width=SCALE)
            x += 22
        draw_text(img, x, 216, label, SEMI_BOLD, fit(label, SEMI_BOLD, 21, 320), DIM)
        draw_text(img, x, 266, value, BOLD, fit(value, BOLD, 50, 320), MINT)
        draw_text(img, x, 300, note, SEMI_BOLD, fit(note, SEMI_BOLD, 24, 320), CYAN)


def draw_strips(img, data: CardData) -> None:
    """One price strip per exchange. The one asked for is thicker, with larger text."""
    draw_text(img, SIDE, 340, data.strips_label, SEMI_BOLD,
              fit(data.strips_label, SEMI_BOLD, 21, WIDTH - 2 * SIDE), DIM)
    prices = {code: data.prices.get(code) for code in STRIP_ORDER}
    lengths = strip_lengths(prices)
    price_room = WIDTH - SIDE - STRIP_RIGHT - 14
    y = 354
    for code in STRIP_ORDER:
        price, style = prices[code], strip_style(code, data.market)
        height, inset, letters, weight = (26, 3, 22, SEMI_BOLD) if style == "plain" \
            else (44, 0, 34, BOLD)
        colour = {"gold": GOLD, "cyan": CYAN, "plain": DIM}[style]
        top, bottom, middle = y + inset, y + height - inset, y + height / 2
        # The empty strip, then the filled part on top of it.
        draw_box(img, (STRIP_LEFT, top, STRIP_RIGHT, bottom), 5,
                 (60, 42, 8, 130) if style == "gold" else (10, 60, 54, 130))
        if price is not None:
            end = STRIP_LEFT + (STRIP_RIGHT - STRIP_LEFT) * lengths[code]
            box = (STRIP_LEFT, top, end, bottom)
            if style == "gold":
                draw_wheat_strip(img, box)
            elif style == "cyan":
                draw_halo(img, box, CYAN)
                draw_box(img, box, 5, (40, 176, 190, 255), (190, 250, 255), 1)
            else:
                draw_box(img, box, 4, (32, 146, 112, 255))
        shown = data.no_trades if price is None else f"{price:,.2f}"
        shown_colour = colour if style != "plain" else DIM if price is None else MINT
        draw_text(img, SIDE, middle, code, weight, letters, colour, "lm")
        draw_text(img, WIDTH - SIDE, middle, shown, weight, fit(shown, weight, letters, price_room),
                  shown_colour, "rm")
        y += height + 5


def finish(img, light, dice: random.Random) -> Image.Image:
    """Shrink to the final size, then add the haze, noise, glow, scan-lines and split-colour edge.

    light: from make_light(). dice: decides where the noise goes.
    """
    small = img.convert("RGB").resize((WIDTH, HEIGHT), Image.LANCZOS)
    small = add_noise(shine(small, light, GLOW_OVER), light, dice)
    glow = small.filter(ImageFilter.GaussianBlur(7)).point(lambda value: int(value * .22))
    out = ImageChops.screen(small, glow)
    lines = Image.new("L", (WIDTH, HEIGHT), 255)
    draw = ImageDraw.Draw(lines)
    for y in range(0, HEIGHT, 6):
        draw.rectangle((0, y, WIDTH, y + 1), fill=192)
        draw.line((0, y + 2, WIDTH, y + 2), fill=228)
    out = ImageChops.multiply(out, Image.merge("RGB", (lines,) * 3))

    # Everything outside the rounded outline is see-through.
    inside = Image.new("L", (WIDTH * SCALE, HEIGHT * SCALE))
    ImageDraw.Draw(inside).rounded_rectangle(
        big((EDGE, EDGE, WIDTH - EDGE, HEIGHT - EDGE)), 30 * SCALE, fill=255)
    inside = inside.resize((WIDTH, HEIGHT), Image.LANCZOS)
    clear = Image.new("L", (WIDTH, HEIGHT))
    red, green, blue = [Image.composite(band, clear, inside) for band in out.split()]

    # Split colours: near the edges, red slips left and blue slips right. `rim` is strongest at the
    # outline and gone before it reaches any text.
    rim = Image.new("L", (WIDTH, HEIGHT), 255)
    draw = ImageDraw.Draw(rim)
    for i in range(24):
        inset = EDGE + 8 + i
        draw.rounded_rectangle((inset, inset, WIDTH - inset, HEIGHT - inset), 24,
                               fill=int(255 * (1 - (i + 1) / 24)))

    def slip(band, dx, dy):
        """Move one colour a little, only near the edges."""
        moved = Image.new("L", (WIDTH, HEIGHT))
        moved.paste(band, (dx, dy))
        return Image.composite(moved, band, rim)

    red, blue = slip(red, -4, -1), slip(blue, 4, 1)
    # Outside the outline, a coloured fringe is only as solid as its colour is bright.
    solid = ImageChops.lighter(inside, ImageChops.lighter(red, blue))
    return Image.merge("RGBa", (red, green, blue, solid)).convert("RGBA")


# ---------------------------------------------------------------------------
# The whole card
# ---------------------------------------------------------------------------

def draw_card(data: CardData, pattern=None) -> bytes:
    """Draw the whole card and return it as a PNG file, in memory.

    pattern: picks the scatter of the banner's tiles, the hologram light and its noise. Left out,
             every card gets new random ones (Tartarus's choice). A fixed value always gives the
             same picture, which tests use.
    """
    name_end = SIDE + text_width(data.name, BOLD, fit(data.name, BOLD, 62, name_room(data)))
    dice = random.Random(pattern)
    light = make_light(dice)
    # The light goes on before the words and strips, so it shines behind them.
    img = shine(draw_background(name_end, pattern), light, GLOW_BEHIND).convert("RGBA")
    draw_banner_text(img, data)
    draw_numbers(img, data)
    draw_strips(img, data)
    # A bright outline, which is what splits into colours at the edges.
    ImageDraw.Draw(img).rounded_rectangle(
        big((EDGE, EDGE, WIDTH - EDGE, HEIGHT - EDGE)), 30 * SCALE, outline=(190, 250, 240),
        width=5 * SCALE)
    file = io.BytesIO()
    finish(img, light, dice).save(file, "PNG")
    return file.getvalue()
