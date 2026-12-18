"""Creates Fauna's Discord connection and plugs in each feature.

FaunaBot is the "client": the part that logs in to Discord and receives events.
It also holds the shared things every feature needs: the settings, the item names,
the latest price data and the saved state. Features are added in setup_features().
"""

import asyncio
import logging
import sys
import time
from datetime import datetime, timezone

import discord
from discord import app_commands

from fauna import prices as prices_module
from fauna.features import admin, alerts, credits, help, mat, say, status, triggers, welcome
from fauna.state import feature_enabled, save_state

log = logging.getLogger("fauna")


def _log_if_crashed(task: asyncio.Task) -> None:
    """Write the error to the log if a background task stopped because of an error."""
    if not task.cancelled() and task.exception() is not None:
        log.error("The price updater stopped because of an error: %r", task.exception())


def utc_now() -> datetime:
    """The current time in UTC (the time zone the price data uses)."""
    return datetime.now(timezone.utc)


def make_intents() -> discord.Intents:
    """The kinds of Discord events Fauna asks for.

    guilds: basic server information. members (privileged): to see people joining, for the
    welcome post. message_content (privileged): to read messages for word triggers (nothing is
    stored). Both privileged ones must be switched on in the Discord developer portal.
    """
    intents = discord.Intents.none()
    intents.guilds = True
    intents.members = True
    intents.guild_messages = True
    intents.message_content = True
    return intents


class FaunaBot(discord.Client):
    """Fauna herself: the Discord connection plus the data her features share."""

    def __init__(self, config, materials, prices_data, state, paths, on_pull=None):
        super().__init__(
            intents=make_intents(),
            # By default nobody can be pinged by Fauna's messages. Features that need a
            # mention (the welcome post, /faunasay) allow it on that one message only.
            allowed_mentions=discord.AllowedMentions.none(),
        )
        self.config = config
        self.materials = materials
        self.prices = prices_data       # the latest PriceData (None if nothing downloaded yet)
        self.state = state              # the saved state (status flag etc.)
        self.paths = paths              # where prices.json and state.json live
        self.on_pull = on_pull          # optional: called after each pull (prints the status)
        self.guild = discord.Object(id=config["discord"]["guild_id"])  # the one server
        self.tree = app_commands.CommandTree(self)  # holds the slash commands
        self._updater_task = None
        self._pull_lock = asyncio.Lock()
        self.extra_events = {}  # event name -> list of feature functions to run for it
        self.pull_listeners = []  # feature functions to run after every pull attempt
        self.setup_features()

    def add_listener(self, function, event_name: str) -> None:
        """Let a feature run `function` whenever a Discord event happens, e.g. "on_member_join".

        Several features can listen to the same event (the welcome post and, later, alerts).
        """
        self.extra_events.setdefault(event_name, []).append(function)

    def dispatch(self, event, /, *args, **kwargs) -> None:
        """discord.py calls this for every event. We also run the features' listeners.

        This mirrors how discord.py's own "commands.Bot" adds listeners.
        """
        super().dispatch(event, *args, **kwargs)
        for function in self.extra_events.get("on_" + event, []):
            self._schedule_event(function, "on_" + event, *args, **kwargs)

    def now_utc(self) -> datetime:
        """The current date and time in UTC."""
        return utc_now()

    def clock_seconds(self) -> float:
        """A steady clock in seconds, used for cooldowns."""
        return time.monotonic()

    def setup_features(self) -> None:
        """Plug in each feature. Later steps add their features here."""
        mat.setup(self)
        welcome.setup(self)
        admin.setup(self)
        status.setup(self)
        alerts.setup(self)
        say.setup(self)
        credits.setup(self)
        help.setup(self)
        triggers.setup(self)

    def receive_prices(self, new_prices, status) -> None:
        """Called after every pull attempt: keep the newest data for /mat to use."""
        if new_prices is not None:
            self.prices = new_prices
        if self.on_pull:
            self.on_pull(new_prices, status)

    async def pull_now(self) -> str:
        """Download prices once (scheduled or forced by a moderator) and return the status.

        The lock makes sure two pulls never run at the same time.
        """
        async with self._pull_lock:
            new_prices, status = await prices_module.pull_once(
                self.config, self.paths["prices"], self.state, self.now_utc())
            save_state(self.paths["state"], self.state)
            self.receive_prices(new_prices, status)
            for listener in self.pull_listeners:
                await listener(self.state["last_pull_ok"])
            return status

    def add_pull_listener(self, function) -> None:
        """Let a feature run `function(pull_ok)` after every pull attempt (used by alerts)."""
        self.pull_listeners.append(function)

    async def post_admin(self, text: str) -> None:
        """Post a message in the admin channel. Problems are logged, never crash Fauna.

        Waits until Fauna is fully connected first, because the very first pull starts while
        she is still logging in.
        """
        await self.wait_until_ready()
        channel_id = self.config["channels"]["admin"]
        channel = self.get_channel(channel_id)
        if channel is None:
            log.error("Admin alert not posted: channel %s was not found (check [channels] admin "
                      "in config.toml and that Fauna can see it). Alert: %s", channel_id, text)
            return
        try:
            await channel.send(text)  # mentions are off by default, so nobody is pinged
        except discord.HTTPException as error:
            log.error("Admin alert not posted in channel %s: %s. Alert: %s", channel_id, error, text)

    def save(self) -> None:
        """Save the state (status, switches) to data/state.json."""
        save_state(self.paths["state"], self.state)

    async def setup_hook(self) -> None:
        """Runs once while Fauna logs in, before she starts receiving events.

        1. Register the slash commands with the one server (guild-scoped, so they update at once).
        2. Start the price updater (pull now, then every few hours) in the background.
        """
        try:
            await self.tree.sync(guild=self.guild)
        except discord.Forbidden as error:
            # Usually: Fauna is not in the server with guild_id, or was invited without the
            # "applications.commands" scope. Without her commands there is no point running.
            log.error("Could not register slash commands for server %s: %s",
                      self.config["discord"]["guild_id"], error)
            print("Fauna could not register her slash commands in the server.\n"
                  "Check that [discord] guild_id in config.toml is the right server, and that\n"
                  "Fauna was invited with both the 'bot' and 'applications.commands' scopes.",
                  file=sys.stderr)
            await self.close()
            return
        self._updater_task = asyncio.create_task(prices_module.run_price_updater(
            self.pull_now,
            self.config["prices"]["pull_every_hours"] * 3600,
            enabled=lambda: feature_enabled(self.state, "pricepull"),
        ))
        # If the updater ever stops because of an unexpected error, write it to the error log.
        self._updater_task.add_done_callback(_log_if_crashed)

    async def on_ready(self) -> None:
        """Runs when Fauna is connected and ready."""
        print(f"Fauna is online as {self.user}. Slash commands are registered for the server.")
