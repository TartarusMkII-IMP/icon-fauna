"""Tests for the startup and shutdown messages. No Discord needed.

The stop tests really run Fauna's own start and stop code (discord.py's `run`), with only the
connection itself replaced by a fake that waits forever, like a quiet server would.
"""

import asyncio
import os
import signal
import sys

import pytest

from tests.conftest import FIXTURES
from fauna import bot as bot_module
from fauna.bot import FaunaBot
from fauna.config import ConfigError, load_config
from fauna.features.startstop import startup_text
from fauna.names import load_materials
from fauna.state import load_state

STARTED = "I am online. All systems are ready."
AFTER_UNEXPECTED = "I am online again. My last shutdown was unexpected."
STOPPING = "I am shutting down. Goodbye for now."


@pytest.fixture
def make_bot(example_config_path, tmp_path, monkeypatch):
    """Makes a Fauna. Making a second one is like restarting: it reads the same state.json."""
    paths = {"prices": tmp_path / "p.json", "state": tmp_path / "s.json"}

    def make():
        bot = FaunaBot(load_config(example_config_path),
                       load_materials(FIXTURES / "sample_materials.csv"), None,
                       load_state(paths["state"]), paths)
        bot.posted = []

        async def fake_post_admin(text):
            bot.posted.append(text)

        monkeypatch.setattr(bot, "post_admin", fake_post_admin)
        return bot

    return make


async def become_ready(bot):
    """Run the functions features have hooked to Discord's "ready" event."""
    for listener in bot.extra_events["on_ready"]:
        await listener()


def run_until(bot, monkeypatch, ending, ready=True):
    """Run Fauna with discord.py's own `run`, bring her online, then call `ending`."""
    async def fake_start(token, *, reconnect=True):
        bot._listen_for_stop_signal()  # normally done by setup_hook while logging in
        if ready:
            await become_ready(bot)
        ending()
        await asyncio.sleep(30)  # the connection: stays open until something stops it
        raise AssertionError("Fauna was not stopped")

    monkeypatch.setattr(bot, "start", fake_start)
    bot.run("not a real token", log_handler=None)


def ctrl_c():
    signal.raise_signal(signal.SIGINT)


def server_stop():
    os.kill(os.getpid(), signal.SIGTERM)


def crash():
    raise RuntimeError("something broke")


not_on_windows = pytest.mark.skipif(sys.platform == "win32", reason="Windows has no SIGTERM signal")
NORMAL_STOPS = [ctrl_c, pytest.param(server_stop, marks=not_on_windows)]


# --- Startup -----------------------------------------------------------------

def test_startup_wording(example_config_path):
    phrases = load_config(example_config_path)["phrases"]["startstop"]
    assert startup_text(False, phrases) == STARTED
    assert startup_text(True, phrases) == AFTER_UNEXPECTED


def test_first_start_ever_is_a_normal_start(make_bot):
    bot = make_bot()
    asyncio.run(become_ready(bot))
    assert bot.posted == [STARTED]
    assert load_state(bot.paths["state"])["running"] is True


def test_posted_once_even_if_discord_reports_ready_again(make_bot):
    bot = make_bot()
    asyncio.run(become_ready(bot))
    asyncio.run(become_ready(bot))
    assert bot.posted == [STARTED]


def test_start_after_an_unexpected_stop_says_so(make_bot):
    asyncio.run(become_ready(make_bot()))  # online, then gone without a goodbye
    second = make_bot()
    asyncio.run(become_ready(second))
    assert second.posted == [AFTER_UNEXPECTED]


# --- Stopping ----------------------------------------------------------------

@pytest.mark.parametrize("stop", NORMAL_STOPS)
def test_normal_stop_says_goodbye_and_the_next_start_is_normal(make_bot, monkeypatch, stop):
    bot = make_bot()
    run_until(bot, monkeypatch, stop)
    assert bot.posted == [STARTED, STOPPING]
    assert bot.is_closed()
    assert load_state(bot.paths["state"])["running"] is False
    second = make_bot()
    asyncio.run(become_ready(second))
    assert second.posted == [STARTED]


@not_on_windows
def test_a_repeated_stop_signal_does_not_cut_the_goodbye_short(make_bot, monkeypatch):
    bot = make_bot()

    async def slow_post(text):
        if text == STOPPING:
            server_stop()  # the second signal arrives while the goodbye is being sent
            await asyncio.sleep(0.05)
        bot.posted.append(text)

    monkeypatch.setattr(bot, "post_admin", slow_post)
    run_until(bot, monkeypatch, server_stop)
    assert bot.posted == [STARTED, STOPPING]


def test_crash_says_nothing_and_the_next_start_reports_it(make_bot, monkeypatch):
    bot = make_bot()
    with pytest.raises(RuntimeError):
        run_until(bot, monkeypatch, crash)
    assert bot.posted == [STARTED]
    assert load_state(bot.paths["state"])["running"] is True
    second = make_bot()
    asyncio.run(become_ready(second))
    assert second.posted == [AFTER_UNEXPECTED]


def test_stopped_before_coming_online_says_nothing(make_bot, monkeypatch):
    bot = make_bot()
    run_until(bot, monkeypatch, ctrl_c, ready=False)
    assert bot.posted == []


def test_stopped_before_coming_online_keeps_an_earlier_crash_note(make_bot, monkeypatch):
    """Crash, then a start that never gets online: the next real start still reports the crash."""
    asyncio.run(become_ready(make_bot()))
    run_until(make_bot(), monkeypatch, ctrl_c, ready=False)
    third = make_bot()
    asyncio.run(become_ready(third))
    assert third.posted == [AFTER_UNEXPECTED]


async def _never_sent():
    await asyncio.sleep(30)


async def _no_internet():
    raise ConnectionError("no route to host")


@pytest.mark.parametrize("problem", [_never_sent, _no_internet])
def test_a_goodbye_that_cannot_be_sent_never_blocks_the_stop(make_bot, monkeypatch, caplog, problem):
    monkeypatch.setattr(bot_module, "STOP_WAIT_SECONDS", 0.05)
    bot = make_bot()

    async def broken_post(text):
        if text == STOPPING:
            await problem()

    monkeypatch.setattr(bot, "post_admin", broken_post)
    run_until(bot, monkeypatch, ctrl_c)
    assert bot.is_closed()
    assert "Could not finish the shutdown message" in caplog.text
    assert load_state(bot.paths["state"])["running"] is False  # still counted as a normal stop


# --- Settings ----------------------------------------------------------------

def test_missing_phrases_are_named(example_config_path):
    """An older config.toml without the new section gets a list of what to add."""
    text = example_config_path.read_text(encoding="utf-8")
    for key in ("started = ", "started_after_unexpected = ", "stopping = "):
        text = text.replace("\n" + key, "\n# " + key)
    example_config_path.write_text(text, encoding="utf-8")
    with pytest.raises(ConfigError, match=r"3 problem\(s\)") as caught:
        load_config(example_config_path)
    assert "[phrases.startstop] stopping is missing" in str(caught.value)
