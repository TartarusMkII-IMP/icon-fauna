"""Checks that Fauna can be put together and /mat is registered, without connecting to Discord."""

import discord
import pytest

from tests.conftest import FIXTURES
from fauna.bot import FaunaBot
from fauna.config import load_config
from fauna.names import load_materials
from fauna.state import DEFAULT_STATE


@pytest.fixture
def bot(example_config_path, tmp_path):
    config = load_config(example_config_path)
    return FaunaBot(config, load_materials(FIXTURES / "sample_materials.csv"), None,
                    dict(DEFAULT_STATE), {"prices": tmp_path / "p.json", "state": tmp_path / "s.json"})


def test_mat_registered_for_the_one_server_only(bot):
    commands = bot.tree.get_commands(guild=bot.guild, type=discord.AppCommandType.chat_input)
    assert sorted(command.name for command in commands) == [
        "arch", "archadd", "archedit", "archlist", "archremove",
        "faunacredits", "faunahelp", "faunapull", "faunasay", "faunastatus", "faunatoggle", "mat", "report"]
    menus = bot.tree.get_commands(guild=bot.guild, type=discord.AppCommandType.message)
    assert [menu.name for menu in menus] == ["Report to moderators"]
    assert bot.tree.get_commands() == []  # nothing registered globally


def test_mat_options(bot):
    mat = bot.tree.get_command("mat", guild=bot.guild)
    ticker, market = mat.parameters
    assert ticker.name == "ticker" and ticker.required
    assert market.name == "market" and not market.required
    assert [choice.value for choice in market.choices] == ["IC1", "NC1", "CI1", "AI1", "CI2", "NC2"]
    assert mat.description == "Look up the 7-day price and volume of a material."


def test_mentions_are_off_by_default(bot):
    mentions = bot.allowed_mentions
    assert not mentions.everyone and not mentions.users and not mentions.roles


def test_new_prices_are_kept_and_failed_pull_keeps_old(bot):
    bot.receive_prices("new data", "healthy")
    assert bot.prices == "new data"
    bot.receive_prices(None, "failed")
    assert bot.prices == "new data"


def test_command_registration_refused_is_explained(bot, monkeypatch, capsys, caplog):
    """Wrong server ID or missing invite scope: a plain message, then Fauna stops."""
    import asyncio
    from types import SimpleNamespace

    async def refuse(guild=None):
        raise discord.Forbidden(SimpleNamespace(status=403, reason="Forbidden"),
                                {"code": 50001, "message": "Missing Access"})

    closed = []

    async def fake_close():
        closed.append(True)

    monkeypatch.setattr(bot.tree, "sync", refuse)
    monkeypatch.setattr(bot, "close", fake_close)
    asyncio.run(bot.setup_hook())
    assert closed == [True]
    assert "applications.commands" in capsys.readouterr().err
    assert "Missing Access" in caplog.text
