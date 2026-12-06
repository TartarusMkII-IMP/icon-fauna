"""Tests for the health alerts, with a fake clock and fake pull results. No Discord needed."""

import asyncio
from datetime import datetime, timedelta, timezone

import pytest

from tests.conftest import FIXTURES
from fauna import prices as prices_module
from fauna.bot import FaunaBot
from fauna.config import load_config
from fauna.features.alerts import CURRENT, PULL_FAILED, STALE, alert_text, decide_alerts
from fauna.names import load_materials
from fauna.state import DEFAULT_STATE, load_state

SAMPLE = (FIXTURES / "sample_all.json").read_bytes()
FRESH = datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc)  # sample data is 5 hours old
LATER = FRESH + timedelta(days=3)                          # sample data is 3 days old: stale


# --- The rules, as plain functions ------------------------------------------

def test_alert_after_every_failed_pull():
    alerts = {}
    assert decide_alerts(False, False, True, alerts) == [PULL_FAILED]
    assert decide_alerts(False, False, True, alerts) == [PULL_FAILED]  # again, every time


def test_no_failed_pull_alert_while_pull_is_switched_off():
    assert decide_alerts(False, False, False, {}) == []


def test_stale_notice_once_then_recovery_once():
    alerts = {}
    assert decide_alerts(True, True, True, alerts) == [STALE]
    assert decide_alerts(True, True, True, alerts) == []        # still stale: no repeat
    assert decide_alerts(True, False, True, alerts) == [CURRENT]
    assert decide_alerts(True, False, True, alerts) == []       # still current: no repeat


def test_feed_down_for_days_gives_both_alerts():
    """Pulls failing AND the data going stale: the failure alert and the one stale notice."""
    alerts = {}
    assert decide_alerts(False, True, True, alerts) == [PULL_FAILED, STALE]
    assert decide_alerts(False, True, True, alerts) == [PULL_FAILED]


def test_alert_wording(example_config_path):
    config = load_config(example_config_path)
    assert alert_text(PULL_FAILED, config).startswith("⚠ Price data pull failed. I am still using")
    assert "more than 2 days old" in alert_text(STALE, config)
    assert alert_text(CURRENT, config) == "✅ Price data is current again."


# --- Through the bot: real pull logic, fake download and fake admin channel ---

@pytest.fixture
def bot(example_config_path, tmp_path, monkeypatch):
    config = load_config(example_config_path)
    state = {**DEFAULT_STATE, "features": {}, "alerts": {}}
    bot = FaunaBot(config, load_materials(FIXTURES / "sample_materials.csv"), None, state,
                   {"prices": tmp_path / "prices.json", "state": tmp_path / "state.json"})
    bot.clock = [FRESH]
    bot.download_works = [True]
    bot.posted = []

    async def fake_fetch(url):
        if not bot.download_works[0]:
            raise ConnectionError("no route to host")
        return SAMPLE

    async def fake_post_admin(text):
        bot.posted.append(text)

    monkeypatch.setattr(prices_module, "fetch_url", fake_fetch)
    monkeypatch.setattr(bot, "now_utc", lambda: bot.clock[0])
    monkeypatch.setattr(bot, "post_admin", fake_post_admin)
    return bot


def pull(bot):
    asyncio.run(bot.pull_now())
    posted, bot.posted = bot.posted, []
    return posted


def test_healthy_pull_posts_nothing(bot):
    assert pull(bot) == []


def test_failed_pulls_each_alert(bot):
    pull(bot)
    bot.download_works[0] = False
    assert len(pull(bot)) == 1
    assert len(pull(bot)) == 1


def test_stale_and_recovery_through_the_bot(bot):
    pull(bot)                      # healthy
    bot.clock[0] = LATER           # three days pass; the feed is down
    bot.download_works[0] = False
    posted = pull(bot)
    assert posted[0].startswith("⚠ Price data pull failed")
    assert posted[1].startswith("⚠ Price data is stale")
    assert len(pull(bot)) == 1     # only the failure alert this time

    # The feed comes back with fresh data.
    bot.download_works[0] = True
    fresh = SAMPLE.replace(b"2026-12-06T07:01", b"2026-12-09T07:01")
    prices_module.fetch_url, original = (lambda url: _bytes(fresh)), prices_module.fetch_url
    try:
        assert pull(bot) == ["✅ Price data is current again."]
        assert pull(bot) == []
    finally:
        prices_module.fetch_url = original


async def _bytes(content):
    return content


def test_stale_notice_not_repeated_after_restart(bot, tmp_path):
    pull(bot)
    bot.clock[0] = LATER
    bot.download_works[0] = False
    pull(bot)  # failure + stale notice
    # "Restart": a new state is loaded from state.json.
    bot.state = load_state(bot.paths["state"])
    assert bot.state["alerts"]["stale_posted"] is True
    assert len(pull(bot)) == 1  # only the failure alert, no second stale notice


def test_no_failure_alerts_while_pull_switched_off(bot):
    pull(bot)
    bot.state["features"]["pricepull"] = False
    bot.download_works[0] = False
    assert pull(bot) == []


def test_mat_warns_when_stale_even_while_pulls_fail(bot):
    """/mat checks the data's age itself, so the warning shows during a long outage too."""
    pull(bot)
    bot.clock[0] = LATER
    bot.download_works[0] = False
    pull(bot)
    from fauna.features.mat import data_is_stale
    assert bot.state["status"] == "failed"
    assert data_is_stale(bot)


def test_post_admin_logs_a_missing_channel(example_config_path, tmp_path, monkeypatch, caplog):
    config = load_config(example_config_path)
    real_bot = FaunaBot(config, {}, None, dict(DEFAULT_STATE),
                        {"prices": tmp_path / "p.json", "state": tmp_path / "s.json"})

    async def ready_now():
        return None

    monkeypatch.setattr(real_bot, "wait_until_ready", ready_now)
    monkeypatch.setattr(real_bot, "get_channel", lambda cid: None)
    asyncio.run(real_bot.post_admin("✅ Price data is current again."))
    assert "Admin alert not posted" in caplog.text
