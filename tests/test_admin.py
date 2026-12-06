"""Tests for the moderator commands and the feature switches. Discord is replaced by fakes."""

import asyncio
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from tests.conftest import FIXTURES
from fauna import prices as prices_module
from fauna.bot import FaunaBot
from fauna.config import load_config
from fauna.features.admin import FEATURES, describe_age, is_moderator, set_feature, status_report
from fauna.names import load_materials
from fauna.prices import parse_prices
from fauna.state import DEFAULT_STATE, feature_enabled, load_state

SAMPLE = (FIXTURES / "sample_all.json").read_bytes()
PRICES = parse_prices(SAMPLE)
NOW = datetime(2026, 12, 6, 12, 2, tzinfo=timezone.utc)  # 5 hours after the sample data


@pytest.fixture
def config(example_config_path):
    return load_config(example_config_path)


def fresh_state():
    return {**DEFAULT_STATE, "features": {}, "alerts": {}}


# --- Plain functions ---------------------------------------------------------

def test_role_check():
    assert is_moderator([1, 2, 1579104065642569829], 1579104065642569829)
    assert not is_moderator([1, 2], 1579104065642569829)
    assert not is_moderator([], 1579104065642569829)


def test_age_in_plain_words():
    assert describe_age(NOW - timedelta(hours=5), NOW) == "5 hours"
    assert describe_age(NOW - timedelta(hours=1), NOW) == "1 hour"
    assert describe_age(NOW - timedelta(minutes=12), NOW) == "12 minutes"
    assert describe_age(NOW - timedelta(days=2, hours=3), NOW) == "2 days 3 hours"


def test_status_report(config):
    state = fresh_state()
    state.update(status="healthy", last_pull_ok=True, last_pull_time=NOW.isoformat())
    state["features"]["triggers"] = False
    text = status_report(state, PRICES, NOW, config["phrases"]["admin"])
    lines = text.split("\n")
    assert lines[0] == "**Price data status:** healthy"
    assert lines[1].startswith("**Newest data:** <t:") and lines[1].endswith(", 5 hours old")
    assert lines[2] == f"**Last pull:** <t:{int(NOW.timestamp())}:f>, worked"
    assert lines[3] == ("**Features:** welcome on · mat on · triggers off · faunasay on · "
                        "faunacredits on · faunahelp on · pricepull on")


def test_status_report_before_any_data(config):
    text = status_report(fresh_state(), None, NOW, config["phrases"]["admin"])
    assert "**Price data status:** unknown" in text
    assert "none downloaded yet" in text
    assert "**Last pull:** none yet" in text


def test_each_switch_changes_state():
    state = fresh_state()
    for feature in FEATURES:
        set_feature(state, feature, False)
        assert not feature_enabled(state, feature)
        set_feature(state, feature, True)
        assert feature_enabled(state, feature)
    with pytest.raises(ValueError):
        set_feature(state, "nonsense", False)


# --- The commands, with fake Discord objects --------------------------------

class FakeResponse:
    def __init__(self, log):
        self.log = log

    async def send_message(self, content=None, *, embed=None, ephemeral=False):
        self.log.append((content, embed, ephemeral))


class FakeFollowup:
    def __init__(self, log):
        self.log = log

    async def send(self, content=None, *, ephemeral=False):
        self.log.append((content, None, ephemeral))


def fake_interaction(role_ids, user_id=42):
    log = []
    user = SimpleNamespace(id=user_id, roles=[SimpleNamespace(id=r) for r in role_ids])
    return SimpleNamespace(user=user, response=FakeResponse(log), followup=FakeFollowup(log)), log


def choice(value):
    return SimpleNamespace(value=value)


@pytest.fixture
def bot(config, tmp_path, monkeypatch):
    bot = FaunaBot(config, load_materials(FIXTURES / "sample_materials.csv"), PRICES,
                   fresh_state(), {"prices": tmp_path / "prices.json", "state": tmp_path / "state.json"})

    async def fake_fetch(url):
        return SAMPLE

    monkeypatch.setattr(prices_module, "fetch_url", fake_fetch)
    monkeypatch.setattr(bot, "now_utc", lambda: NOW)  # a fixed "now", so the data is fresh
    bot.posted = []

    async def fake_post_admin(text):
        bot.posted.append(text)

    monkeypatch.setattr(bot, "post_admin", fake_post_admin)
    return bot


def run(bot, name, interaction, *args):
    command = bot.tree.get_command(name, guild=bot.guild)
    asyncio.run(command.callback(interaction, *args))


@pytest.fixture
def mod_roles(config):
    return [123, config["roles"]["moderator"]]


@pytest.mark.parametrize("name, args", [
    ("faunastatus", ()), ("faunapull", ()), ("faunatoggle", (choice("welcome"), choice("off"))),
])
def test_non_moderators_are_refused(bot, name, args):
    interaction, log = fake_interaction([123])
    run(bot, name, interaction, *args)
    assert log == [("Sorry, this command is for moderators only.", None, True)]
    assert feature_enabled(bot.state, "welcome")  # nothing changed


def test_status_command_for_moderator(bot, mod_roles):
    interaction, log = fake_interaction(mod_roles)
    run(bot, "faunastatus", interaction)
    text, _, ephemeral = log[0]
    assert text.startswith("**Price data status:**") and ephemeral


def test_toggle_saves_and_survives_a_restart(bot, mod_roles):
    interaction, log = fake_interaction(mod_roles)
    run(bot, "faunatoggle", interaction, choice("welcome"), choice("off"))
    assert log == [("welcome is now off.", None, True)]
    reloaded = load_state(bot.paths["state"])  # as if Fauna restarted
    assert not feature_enabled(reloaded, "welcome")
    assert feature_enabled(reloaded, "mat")


def test_force_pull_and_its_cooldown(bot, mod_roles, monkeypatch):
    clock = [1000.0]
    monkeypatch.setattr(bot, "clock_seconds", lambda: clock[0])
    interaction, log = fake_interaction(mod_roles)
    run(bot, "faunapull", interaction)
    assert log[0] == ("I am pulling fresh price data now…", None, True)
    assert log[1] == ("Pull finished. My price data status: healthy.", None, True)
    assert bot.paths["prices"].read_bytes() == SAMPLE
    assert load_state(bot.paths["state"])["last_pull_ok"] is True

    clock[0] += 8  # 8 seconds later, another moderator tries
    interaction, log = fake_interaction(mod_roles, user_id=7)
    run(bot, "faunapull", interaction)
    assert log == [("Please wait 12 more seconds before pulling again.", None, True)]

    clock[0] += 12
    interaction, log = fake_interaction(mod_roles)
    run(bot, "faunapull", interaction)
    assert log[0][0] == "I am pulling fresh price data now…"


def test_force_pull_works_while_scheduled_pull_is_off(bot, mod_roles):
    set_feature(bot.state, "pricepull", False)
    interaction, log = fake_interaction(mod_roles)
    run(bot, "faunapull", interaction)
    assert log[1][0].startswith("Pull finished.")


def test_disabled_mat_answers_with_disabled_message(bot):
    set_feature(bot.state, "mat", False)
    interaction, log = fake_interaction([])
    run(bot, "mat", interaction, "rat", None)
    assert log == [("This function is currently disabled.", None, True)]


def test_mat_still_works_when_on(bot):
    interaction, log = fake_interaction([])
    run(bot, "mat", interaction, "rat", None)
    content, embed, ephemeral = log[0]
    assert embed.title == "Basic Rations (RAT) · IC1" and not ephemeral
