"""Tests for private reports: delivery, the cards, pings, privacy, and what the member is told.

Discord is replaced by fakes, so nothing here needs a connection.
"""

import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace

import discord
import pytest

from tests.conftest import FIXTURES
from fauna.bot import FaunaBot
from fauna.config import ConfigError, load_config
from fauna.features.report import ReportForm, build_cards
from fauna.names import load_materials
from fauna.state import DEFAULT_STATE

DELIVERED = "Report delivered to the moderators."
NOT_DELIVERED = "I could not deliver your report. Please contact a moderator another way."
NOW = datetime(2026, 12, 23, 12, 0, tzinfo=timezone.utc)
REPORT = "Secret report text @everyone <@99>"


@pytest.fixture
def config(example_config_path):
    return load_config(example_config_path)


class Channel:
    """A fake channel that keeps what is posted, or fails with `error`."""

    def __init__(self, error=None):
        self.posts, self.error = [], error

    async def send(self, text, embeds=None, allowed_mentions=None):
        if self.error:
            raise self.error
        self.posts.append(SimpleNamespace(text=text, cards=embeds, mentions=allowed_mentions))


class Member:
    """A fake interaction: the member who reports, and everything they are shown."""

    def __init__(self, user_id=42):
        self.user = SimpleNamespace(id=user_id, name="secret_member", roles=[])
        self.channel_id = 555
        self.sent, self.forms, self.deferred = [], [], []
        self.response = SimpleNamespace(
            send_message=self._send, send_modal=self._open, defer=self._defer)
        self.followup = SimpleNamespace(send=self._send)

    async def _send(self, text, ephemeral=False):
        assert ephemeral, "everything the member is told must be private"
        self.sent.append(text)

    async def _open(self, form):
        self.forms.append(form)

    async def _defer(self, ephemeral=False, thinking=False):
        assert ephemeral, "the 'thinking' message must be private too"
        self.deferred.append(thinking)


@pytest.fixture
def clock():
    return [1000.0]


@pytest.fixture
def bot(config, tmp_path, monkeypatch, clock):
    state = {**DEFAULT_STATE, "features": {}, "alerts": {}}
    bot = FaunaBot(config, load_materials(FIXTURES / "sample_materials.csv"), None, state,
                   {"prices": tmp_path / "p.json", "state": tmp_path / "s.json"})
    bot.reports, bot.admin = Channel(), Channel()
    channels = {config["channels"]["reports"]: bot.reports,
                config["channels"]["admin"]: bot.admin}
    monkeypatch.setattr(bot, "get_channel", channels.get)
    monkeypatch.setattr(bot, "clock_seconds", lambda: clock[0])
    monkeypatch.setattr(bot, "now_utc", lambda: NOW)
    return bot


def message(content="Bad words @everyone", files=0):
    return SimpleNamespace(
        content=content, attachments=[object()] * files, created_at=NOW,
        author=SimpleNamespace(id=77, name="secret_author"),
        jump_url="https://discord.com/channels/1/2/3")


def start(bot, member, reported=None):
    """Use /report, or the right-click command when a message is given."""
    if reported is None:
        command = bot.tree.get_command("report", guild=bot.guild)
        return command.callback(member)
    menu = bot.tree.get_command("Report to moderators", guild=bot.guild,
                                type=discord.AppCommandType.message)
    return menu.callback(member, reported)


def report(bot, member, reported=None, text=REPORT):
    """Start a report and, if the form opens, fill it in and send it."""
    async def go():
        await start(bot, member, reported)
        if member.forms:
            form = member.forms.pop()
            form.text_box._value = text
            await form.on_submit(member)
    asyncio.run(go())


def fields(card):
    return {field.name: field.value for field in card.fields}


# --- Delivery and the cards ----------------------------------------------------

def test_report_is_delivered_to_the_reports_channel_only(bot, config):
    member = Member()
    report(bot, member)
    assert member.sent == [DELIVERED] and member.deferred == [True]
    assert bot.admin.posts == []
    post, = bot.reports.posts
    assert post.text == f"<@&{config['roles']['moderator']}> A new report has arrived."
    card, = post.cards
    assert card.description == REPORT
    stamp = f"<t:{int(NOW.timestamp())}:f>"
    assert fields(card) == {
        "Sent by": r"<@42> (secret\_member)", "Sent from": "<#555>", "Sent at": stamp}


def test_reported_message_is_copied_on_a_second_card(bot):
    member = Member()
    report(bot, member, message(files=2))
    assert member.sent == [DELIVERED] and bot.admin.posts == []
    first, second = bot.reports.posts[0].cards
    assert first.description == REPORT
    assert second.description == "Bad words @everyone"
    assert fields(second) == {
        "Written by": r"<@77> (secret\_author)", "Written at": f"<t:{int(NOW.timestamp())}:f>",
        "Link": "https://discord.com/channels/1/2/3", "Attached files (not copied)": "2"}


def test_message_without_text_says_so(bot):
    report(bot, Member(), message(content=""))
    assert bot.reports.posts[0].cards[1].description == "(This message has no text.)"


def test_the_longest_report_and_message_fit(config):
    sender = SimpleNamespace(id=10 ** 18, name="_" * 32)
    long_message = message(content="m" * 4000, files=10)
    long_message.author = sender
    phrases = dict(config["phrases"]["report"])
    cards = build_cards("r" * 1500, sender, 10 ** 18, NOW, long_message, phrases)
    assert sum(len(card) for card in cards) <= 6000
    assert (cards[0].description, cards[1].description) == ("r" * 1500, "m" * 4000)
    # With longer labels it would go over Discord's limit: only the copy is shortened.
    phrases["card_title"] = phrases["message_title"] = "t" * 100
    cards = build_cards("r" * 1500, sender, 10 ** 18, NOW, long_message, phrases)
    assert sum(len(card) for card in cards) == 6000
    assert cards[0].description == "r" * 1500 and cards[1].description.endswith("m…")


def test_only_the_moderator_role_can_be_pinged(bot, config):
    report(bot, Member(), message())
    post = bot.reports.posts[0]
    assert post.mentions.to_dict() == {"parse": [], "replied_user": False,
                                       "roles": [config["roles"]["moderator"]]}
    assert "@everyone" not in post.text and "<@99>" not in post.text


# --- The form ------------------------------------------------------------------

def test_form_contents(bot):
    member = Member()
    asyncio.run(start(bot, member))
    form = member.forms[0].to_dict()
    notice, label = form["components"]
    assert form["title"] == "Report to moderators"
    assert notice["content"] == "Only the moderators will read this. They will see that you sent it."
    assert label["label"] == "What happened?" and label["component"]["max_length"] == 1500


def test_blank_report_is_refused_and_starts_no_cooldown(bot):
    member = Member()
    report(bot, member, text="  \n ")
    report(bot, member)
    assert member.sent == ["The report was empty. Nothing was sent.", DELIVERED]
    assert len(bot.reports.posts) == 1


# --- Failed delivery -----------------------------------------------------------

def refusal(kind, status, code):
    return kind(SimpleNamespace(status=status, reason="x"), {"code": code, "message": REPORT})


@pytest.mark.parametrize("error, logged", [
    (refusal(discord.Forbidden, 403, 50013), "Forbidden, Discord error code 50013"),
    (refusal(discord.HTTPException, 400, 50035), "HTTPException, Discord error code 50035"),
    (OSError("no route " + REPORT), "OSError"),
    (asyncio.TimeoutError(), "TimeoutError"),
    (None, "was not found"),
])
def test_failed_delivery(bot, config, caplog, monkeypatch, error, logged):
    """The member gets the truth and their text back; the log says nothing about the report."""
    if error is None:
        monkeypatch.setattr(bot, "get_channel", lambda channel_id: None)
    bot.reports.error = error
    member = Member()
    report(bot, member, message())
    assert member.sent == [NOT_DELIVERED, REPORT]
    assert bot.admin.posts == []
    assert logged in caplog.text and str(config["channels"]["reports"]) in caplog.text
    for private in ("Secret", "secret", "Bad words", "42", "77"):
        assert private not in caplog.text.replace(str(config["channels"]["reports"]), "")
    # A failed report starts no cooldown: the form opens again straight away.
    asyncio.run(start(bot, member))
    assert len(member.forms) == 1


def test_an_unexpected_problem_is_logged_by_kind_only(bot, caplog):
    async def go():
        await ReportForm(bot, None, message()).on_error(Member(), ValueError(REPORT))
    asyncio.run(go())
    assert "ValueError" in caplog.text and "Secret" not in caplog.text


# --- Cooldown and switch -------------------------------------------------------

def test_cooldown_is_shared_by_both_ways(bot, clock):
    member, other = Member(), Member(user_id=7)
    report(bot, member)
    clock[0] += 15
    wait = "Please wait 45 more seconds before sending another report."
    report(bot, member, message())
    report(bot, member)
    assert member.sent == [DELIVERED, wait, wait]
    report(bot, other)
    clock[0] += 45
    report(bot, member, message())
    assert other.sent == [DELIVERED] and member.sent[-1] == DELIVERED


def test_the_switch_covers_both_ways_but_not_an_open_form(bot):
    member = Member()
    asyncio.run(start(bot, member))
    form = member.forms.pop()
    form.text_box._value = "Already typing"
    bot.state["features"]["report"] = False
    report(bot, member)
    report(bot, member, message())
    assert member.sent == ["This function is currently disabled."] * 2 and not bot.reports.posts
    asyncio.run(form.on_submit(member))
    assert member.sent[-1] == DELIVERED


# --- Settings ------------------------------------------------------------------

def test_same_id_for_reports_and_admin_is_refused(example_config_path):
    text = example_config_path.read_text(encoding="utf-8")
    example_config_path.write_text(
        text.replace("reports = 1585141648738877532", "reports = 1579107452396503040"),
        encoding="utf-8")
    with pytest.raises(ConfigError, match="are the same channel"):
        load_config(example_config_path)


def test_too_long_menu_name_is_caught(example_config_path):
    text = example_config_path.read_text(encoding="utf-8")
    example_config_path.write_text(
        text.replace('menu_name = "Report to moderators"', f'menu_name = "{"x" * 33}"'),
        encoding="utf-8")
    with pytest.raises(ConfigError, match="menu_name is 33 characters; Discord allows 32"):
        load_config(example_config_path)
