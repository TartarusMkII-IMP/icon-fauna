"""Tests for the moderator commands and the feature switches. Discord is replaced by fakes."""

import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from tests.conftest import FIXTURES
from fauna import prices as prices_module
from fauna.bot import FaunaBot
from fauna.config import load_config
from fauna.features.admin import FEATURES, is_moderator, set_feature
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

    async def defer(self, *, ephemeral=False, thinking=False):
        pass  # the "thinking" message; the follow-up replaces it


class FakeFollowup:
    def __init__(self, log):
        self.log = log

    async def send(self, content=None, *, embed=None, file=None, ephemeral=False):
        self.log.append((content, embed, ephemeral))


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
    ("faunapull", ()), ("faunatoggle", (choice("welcome"), choice("off"))),
])
def test_non_moderators_are_refused(bot, name, args):
    interaction, log = fake_interaction([123])
    run(bot, name, interaction, *args)
    assert log == [("Sorry, this command is for moderators only.", None, True)]
    assert feature_enabled(bot.state, "welcome")  # nothing changed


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
    assert embed.description.startswith("RAT.IC1 | ") and not ephemeral
