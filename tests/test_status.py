"""Tests for /faunastatus: the report, who can use it, and its per-person cooldown (fake clock)."""

from datetime import timedelta

import pytest

from fauna.features.help import build_help
from fauna.features.status import describe_age, status_report
from fauna.state import feature_enabled
from tests.test_admin import (  # noqa: F401  (the bot and config fixtures are reused)
    NOW, PRICES, bot, choice, config, fake_interaction, fresh_state, mod_roles, run,
)


# --- Plain functions ---------------------------------------------------------

def test_age_in_plain_words():
    assert describe_age(NOW - timedelta(hours=5), NOW) == "5 hours"
    assert describe_age(NOW - timedelta(hours=1), NOW) == "1 hour"
    assert describe_age(NOW - timedelta(minutes=12), NOW) == "12 minutes"
    assert describe_age(NOW - timedelta(days=2, hours=3), NOW) == "2 days 3 hours"


def test_status_report(config):
    state = fresh_state()
    state.update(status="healthy", last_pull_ok=True, last_pull_time=NOW.isoformat())
    state["features"]["triggers"] = False
    text = status_report(state, PRICES, NOW, config["phrases"]["status"])
    lines = text.split("\n")
    assert lines[0] == "**Price data status:** healthy"
    assert lines[1].startswith("**Newest data:** <t:") and lines[1].endswith(", 5 hours old")
    assert lines[2] == f"**Last pull:** <t:{int(NOW.timestamp())}:f>, worked"
    assert lines[3] == ("**Features:** welcome on · mat on · archive on · report on · triggers off · ticker-emojis on · faunasay on · "
                        "faunacredits on · faunahelp on · pricepull on")


def test_status_report_before_any_data(config):
    text = status_report(fresh_state(), None, NOW, config["phrases"]["status"])
    assert "**Price data status:** unknown" in text
    assert "none downloaded yet" in text
    assert "**Last pull:** none yet" in text


def test_wording_lives_in_its_own_section(config):
    assert "status_line" in config["phrases"]["status"]
    assert "status_line" not in config["phrases"]["admin"]
    assert not config["phrases"]["status"]["description"].startswith("Moderators")


# --- The command, with fake Discord objects ----------------------------------

@pytest.fixture
def clock(bot, monkeypatch):
    """A fake clock for the cooldown: set clock.now to move time."""
    class Clock:
        now = 1000.0
    monkeypatch.setattr(bot, "clock_seconds", lambda: Clock.now)
    return Clock


def test_regular_member_gets_the_report(bot, clock):
    interaction, log = fake_interaction([123])  # no moderator role
    run(bot, "faunastatus", interaction)
    text, _, ephemeral = log[0]
    assert text.startswith("**Price data status:**") and ephemeral


def test_moderator_gets_the_same_report(bot, clock, mod_roles):
    member, member_log = fake_interaction([123], user_id=1)
    moderator, mod_log = fake_interaction(mod_roles, user_id=2)
    run(bot, "faunastatus", member)
    run(bot, "faunastatus", moderator)
    assert member_log == mod_log
    assert mod_log[0][2] is True  # ephemeral


def test_second_use_within_20_seconds_waits(bot, clock):
    interaction, log = fake_interaction([123], user_id=1)
    run(bot, "faunastatus", interaction)
    clock.now += 12
    run(bot, "faunastatus", interaction)
    assert log[1] == ("Please wait 8 more seconds before using /faunastatus again.", None, True)
    clock.now += 8  # 20 seconds after the first use
    run(bot, "faunastatus", interaction)
    assert log[2][0].startswith("**Price data status:**")


def test_cooldown_is_per_person(bot, clock):
    first, first_log = fake_interaction([123], user_id=1)
    other, other_log = fake_interaction([123], user_id=2)
    run(bot, "faunastatus", first)
    clock.now += 5
    run(bot, "faunastatus", other)
    assert other_log[0][0].startswith("**Price data status:**")


def test_cannot_be_switched_off(bot, clock):
    """There is no 'faunastatus' switch: even with every feature off, it still answers."""
    from fauna.features.admin import FEATURES
    assert "faunastatus" not in FEATURES
    for feature in FEATURES:
        bot.state["features"][feature] = False
    interaction, log = fake_interaction([123])
    run(bot, "faunastatus", interaction)
    assert log[0][0].startswith("**Price data status:**")


def test_pull_and_toggle_still_refuse_members(bot):
    for name, args in (("faunapull", ()), ("faunatoggle", (choice("welcome"), choice("off")))):
        interaction, log = fake_interaction([123])
        run(bot, name, interaction, *args)
        assert log == [("Sorry, this command is for moderators only.", None, True)]
    assert feature_enabled(bot.state, "welcome")


def test_help_lists_faunastatus_for_everyone(config):
    public = build_help([123], 42, config)
    assert len(public) == 1 and "/faunastatus" in public[0]
