"""Tests for the MAT emoji reactions: matching, the list Tartarus edits, and the reactions."""

import asyncio
from types import SimpleNamespace

import discord
import pytest

from tests.conftest import FIXTURES, PROJECT_DIR
from fauna.bot import FaunaBot
from fauna.config import load_config
from fauna.features.matemojis import MatEmoji, find_emojis, is_emoji, load_mat_emojis, make_pattern
from fauna.names import load_materials
from fauna.state import DEFAULT_STATE

RAT, DW = "<:rat:123456789012345678>", "<a:dw:234567890123456789>"


def mats(**emojis):
    """A list with one trigger per MAT: mats(rat="🐀")."""
    return [MatEmoji(make_pattern([trigger]), emoji) for trigger, emoji in emojis.items()]


# --- Matching ----------------------------------------------------------------

@pytest.mark.parametrize("text", [
    "500 rat", "RAT.IC1", "rat/dw", "500rat", "_rat_", "RAT", "Rat?", "**rat**", "(rat)", "wts rat, dw",
    "great rat",  # the first "rat" is inside a word, the second one counts
])
def test_a_ticker_on_its_own_matches(text):
    assert find_emojis(text, mats(rat="🐀")) == ["🐀"]


@pytest.mark.parametrize("text", ["great", "operation", "rats", "rat2", "ratio", "érat", "raté", ""])
def test_a_ticker_inside_something_else_does_not(text):
    assert find_emojis(text, mats(rat="🐀")) == []


def test_common_names_match_only_in_the_exact_form():
    listed = [MatEmoji(make_pattern(["DW", "drinking water", "ration", "rations"]), "💧")]
    for text in ("Drinking Water please", "dw", "one ration", "two rations"):
        assert find_emojis(text, listed) == ["💧"]
    for text in ("drinking", "water", "drinking waters", "rationing"):
        assert find_emojis(text, listed) == []


def test_signs_in_a_trigger_are_plain_text():
    assert find_emojis("axb", [MatEmoji(make_pattern(["a.b"]), "👀")]) == []


def test_order_limit_and_doubles():
    listed = mats(a1="1", b1="2", c1="3", d1="4", e1="5", f1="6")
    assert find_emojis("f1 e1 d1 c1 b1 a1 f1", listed) == ["6", "5", "4", "3", "2"]
    assert find_emojis("b1 a1", mats(a1="👀", b1="👀")) == ["👀"]


# --- The list ----------------------------------------------------------------

@pytest.mark.parametrize("text, expected", [
    (RAT, True), (DW, True), ("🐀", True), ("☀️", True), ("1️⃣", True),
    (":rat:", False), ("rat", False), ("<:rat:12>", False), ("<:rat:>", False), ("🐀 rat", False),
])
def test_what_counts_as_an_emoji(text, expected):
    assert is_emoji(text) is expected


def load(tmp_path, content, encoding="utf-8"):
    path = tmp_path / "mat_emojis.csv"
    path.write_text(content, encoding=encoding)
    return load_mat_emojis(path)


def test_rows_are_read(tmp_path, caplog):
    """Also with the invisible marker, quotes, spaces and empty lines a spreadsheet may leave."""
    listed, waiting = load(tmp_path, f'triggers,emoji\n RAT ; rations;,{RAT}\n\n"DW;drinking water", {DW} '
                                     '\n,\nGRN,\n', encoding="utf-8-sig")
    assert waiting == 1 and caplog.text == ""
    assert find_emojis("rations and drinking water", listed) == [RAT, DW]
    assert find_emojis("grn", listed) == []


@pytest.mark.parametrize("bad", [
    "RAT", "RAT,:rat:", f"RAT,rations,{RAT}", f",{RAT}", f" ; ,{RAT}", f'"RAT,{RAT}', "RAT,rat",
])
def test_a_bad_row_is_skipped_and_noted(tmp_path, caplog, bad):
    listed, waiting = load(tmp_path, f"triggers,emoji\n{bad}\nDW,{DW}\n")
    assert [mat.emoji for mat in listed] == [DW] and waiting == 0
    assert "Line 2 of mat_emojis.csv was skipped" in caplog.text


@pytest.mark.parametrize("content", [b"", b"ticker,emoji\nRAT,x\n", b"RAT,x\n", b"triggers,emoji\n\xff\xfe"])
def test_an_unusable_file_is_noted_and_gives_no_reactions(tmp_path, caplog, content):
    path = tmp_path / "mat_emojis.csv"
    path.write_bytes(content)
    assert load_mat_emojis(path) == ([], 0) and "MAT emoji list" in caplog.text


def test_a_missing_file_is_noted(tmp_path, caplog):
    assert load_mat_emojis(tmp_path / "nothing.csv") == ([], 0) and "could not be read" in caplog.text


def test_the_committed_list_has_no_mistakes(caplog):
    listed, waiting = load_mat_emojis(PROJECT_DIR / "data" / "mat_emojis.csv")
    assert len(listed) + waiting >= 5 and caplog.text == ""


# --- Through the bot -----------------------------------------------------------

@pytest.fixture
def bot(config_path, tmp_path):
    state = {**DEFAULT_STATE, "features": {}, "alerts": {}}
    return FaunaBot(load_config(config_path), load_materials(FIXTURES / "sample_materials.csv"), None,
                    state, {"prices": tmp_path / "p.json", "state": tmp_path / "s.json"},
                    mat_emojis=mats(rat=RAT, dw=DW, fauna="🦌"))


def say(bot, text, author_is_bot=False, guild_id=None, refuse=()):
    """Send a fake message through every feature that listens. Returns the reactions added."""
    added = []

    async def add_reaction(emoji):
        if emoji in refuse:
            raise discord.HTTPException(SimpleNamespace(status=400, reason="Bad Request"), "Unknown Emoji")
        added.append(emoji)

    message = SimpleNamespace(
        content=text, author=SimpleNamespace(id=42, bot=author_is_bot), channel=SimpleNamespace(id=1),
        guild=SimpleNamespace(id=guild_id or bot.config["discord"]["guild_id"]),
        add_reaction=add_reaction)

    async def go():
        for listener in bot.extra_events["on_message"]:
            await listener(message)
    asyncio.run(go())
    return added


def test_reactions_together_with_the_word_triggers(bot):
    assert say(bot, "fauna, dw or rat?") == ["👀", "🦌", DW, RAT]


def test_bots_and_other_servers_are_ignored(bot):
    assert say(bot, "rat", author_is_bot=True) == []
    assert say(bot, "rat", guild_id=5) == []


def test_the_switch_covers_only_this_feature(bot):
    bot.state["features"]["ticker-emojis"] = False
    assert say(bot, "fauna rat") == ["👀"]


def test_a_failed_reaction_is_logged_and_the_others_go_ahead(bot, caplog):
    assert say(bot, "rat dw", refuse=[RAT]) == [DW]
    assert RAT in caplog.text and "Unknown Emoji" in caplog.text
