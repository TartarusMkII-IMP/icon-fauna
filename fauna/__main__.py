"""Starts Fauna. Run it from the project folder with:  uv run python -m fauna

What happens at start-up (Step 1):
  1. Set up the error log (logs/errors.log).
  2. Load and check config.toml, server.toml and token.toml. If something is wrong, explain it in
     plain words and stop.
  3. Load the item names from data/materials.csv. If the file is wrong, explain and stop.
     Then load the Archive (data/archive.json). If it is damaged, explain and stop.
     Then load the MAT emojis (data/mat_emojis.csv). Mistakes in it are logged, but never stop her.
  4. Load the saved state and work out the price data status from the copy we already have.
  5. Connect to Discord, register the slash commands for the server, and start the price
     download (now, then every few hours), printing the status each time.
Stop Fauna with Ctrl+C. Only run one copy per bot token.
"""

import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

import aiohttp
import discord

from fauna import config as config_module
from fauna import names, prices, state as state_module
from fauna.bot import FaunaBot
from fauna.features.arch import ArchiveFileError, load_archive
from fauna.features.matemojis import load_mat_emojis

# The project folder is the folder that holds the `fauna` folder.
# All files are found from here, so it works no matter where you start the command from.
PROJECT_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = PROJECT_DIR / "config.toml"
MATERIALS_PATH = PROJECT_DIR / "data" / "materials.csv"
PRICES_PATH = PROJECT_DIR / "data" / "prices.json"
STATE_PATH = PROJECT_DIR / "data" / "state.json"
MAT_EMOJIS_PATH = PROJECT_DIR / "data" / "mat_emojis.csv"
ARCHIVE_PATH = PROJECT_DIR / "data" / "archive.json"
LOG_PATH = PROJECT_DIR / "logs" / "errors.log"


def setup_error_log(log_path: Path) -> None:
    """Send errors (and only errors) to logs/errors.log, which is kept forever.

    Errors are also shown in the window Fauna runs in. Nothing about members or the token is logged.
    """
    log_path.parent.mkdir(parents=True, exist_ok=True)
    file_handler = logging.FileHandler(log_path, encoding="utf-8")
    file_handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    screen_handler = logging.StreamHandler()
    screen_handler.setFormatter(logging.Formatter("ERROR: %(message)s"))
    root = logging.getLogger()
    root.setLevel(logging.ERROR)
    root.addHandler(file_handler)
    root.addHandler(screen_handler)


def utc_now() -> datetime:
    """The current time in UTC (the time zone the price data uses)."""
    return datetime.now(timezone.utc)


def describe(prices_data, status: str) -> str:
    """A one-line, plain-language summary of the price data for the screen."""
    if prices_data is None or prices_data.newest_timestamp is None:
        return f"Price data status: {status} (no price data downloaded yet)"
    newest = prices_data.newest_timestamp.strftime("%Y-%m-%d %H:%M UTC")
    return (
        f"Price data status: {status} "
        f"({len(prices_data.entries)} entries, newest from {newest})"
    )


def main() -> int:
    """Start Fauna. Returns an exit code: 0 means stopped normally, 1 means a problem."""
    # Step 2: settings. A missing or broken file stops Fauna with a clear message.
    try:
        config = config_module.load_config(CONFIG_PATH)
    except config_module.ConfigError as error:
        print(f"Fauna cannot start.\n\n{error}", file=sys.stderr)
        return 1

    # Only set up the error log once the settings are fine, so a first run without
    # its settings files does not create empty folders.
    setup_error_log(LOG_PATH)

    # Step 3: item names. A wrong materials.csv stops Fauna: we never guess names.
    try:
        materials = names.load_materials(MATERIALS_PATH)
    except names.MaterialsFileError as error:
        print(f"Fauna cannot start.\n\n{error}\n\nPlease ask Tartarus for a correct file.",
              file=sys.stderr)
        return 1
    print(f"Item names loaded: {len(materials)} items.")

    # The moderators' saved responses. A damaged file stops Fauna, so she never overwrites it.
    try:
        archive = load_archive(ARCHIVE_PATH)
    except ArchiveFileError as error:
        print(f"Fauna cannot start.\n\n{error}", file=sys.stderr)
        return 1

    mat_emojis, waiting = load_mat_emojis(MAT_EMOJIS_PATH)
    print(f"MAT emojis loaded: {len(mat_emojis)}. Still without an emoji: {waiting}.")

    # Step 4: saved state and the status of the copy we already have.
    state = state_module.load_state(STATE_PATH)
    current = prices.load_price_file(PRICES_PATH)
    state["status"] = prices.compute_status(
        state["last_pull_ok"],
        current.newest_timestamp if current else None,
        utc_now(),
        config["prices"]["stale_after_days"],
    )
    state_module.save_state(STATE_PATH, state)
    print("At start-up, before downloading: " + describe(current, state["status"]))

    # Step 5: connect to Discord. The price download runs inside Fauna once she is connected.
    if config_module.token_is_placeholder(config):
        print("Fauna cannot start: token.toml still has the placeholder token.\n"
              f"Open token.toml and replace {config_module.TOKEN_PLACEHOLDER} with the bot token.",
              file=sys.stderr)
        return 1

    def after_pull(new_prices, status):
        """Called after every pull attempt: print the result in the window."""
        print(f"[{utc_now():%Y-%m-%d %H:%M} UTC] Price pull done. " + describe(new_prices, status))

    fauna = FaunaBot(config, materials, current, state,
                     {"prices": PRICES_PATH, "state": STATE_PATH, "archive": ARCHIVE_PATH},
                     on_pull=after_pull, archive=archive, mat_emojis=mat_emojis)
    every = config["prices"]["pull_every_hours"]
    print(f"Connecting to Discord. Prices are downloaded now, then every {every} hours. "
          "Press Ctrl+C to stop.")
    try:
        # log_handler=None: keep our own error log set-up instead of discord.py's.
        fauna.run(config["discord"]["token"], log_handler=None)
    except discord.LoginFailure:
        print("Fauna could not log in: Discord did not accept the token in token.toml.\n"
              "Check that you copied the whole token, for the right bot.", file=sys.stderr)
        return 1
    except discord.PrivilegedIntentsRequired:
        print("Fauna could not connect: the Server Members and Message Content intents must be\n"
              "switched on for this bot in the Discord developer portal (Bot page).",
              file=sys.stderr)
        return 1
    except (aiohttp.ClientError, OSError) as error:
        logging.getLogger("fauna").error("Could not connect to Discord: %s", error)
        print("Fauna could not reach Discord. Check this computer's internet connection,\n"
              "then start her again.", file=sys.stderr)
        return 1
    return 0


# This runs only when you start Fauna with `uv run python -m fauna`, not when tests import this file.
if __name__ == "__main__":
    sys.exit(main())
