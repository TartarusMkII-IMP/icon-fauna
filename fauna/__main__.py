"""Starts Fauna. Run it from the project folder with:  python -m fauna

What happens at start-up (Step 1):
  1. Set up the error log (logs/errors.log).
  2. Load and check config.toml. If something is wrong, explain it in plain words and stop.
  3. Load the item names from data/materials.csv. If the file is wrong, explain and stop.
  4. Load the saved state and work out the price data status from the copy we already have.
  5. Download fresh prices now, then every few hours, printing the status each time.
Connecting to Discord is added in Step 2. Stop Fauna with Ctrl+C.
"""

import asyncio
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

from fauna import config as config_module
from fauna import names, prices, state as state_module

# The project folder is the folder that holds the `fauna` folder.
# All files are found from here, so it works no matter where you start the command from.
PROJECT_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = PROJECT_DIR / "config.toml"
MATERIALS_PATH = PROJECT_DIR / "data" / "materials.csv"
PRICES_PATH = PROJECT_DIR / "data" / "prices.json"
STATE_PATH = PROJECT_DIR / "data" / "state.json"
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
    # Step 2: settings. A missing or broken config.toml stops Fauna with a clear message.
    try:
        config = config_module.load_config(CONFIG_PATH)
    except config_module.ConfigError as error:
        print(f"Fauna cannot start.\n\n{error}", file=sys.stderr)
        return 1

    # Only set up the error log once the settings are fine, so a first run without
    # config.toml does not create empty folders.
    setup_error_log(LOG_PATH)

    # Step 3: item names. A wrong materials.csv stops Fauna: we never guess names.
    try:
        materials = names.load_materials(MATERIALS_PATH)
    except names.MaterialsFileError as error:
        print(f"Fauna cannot start.\n\n{error}\n\nPlease ask Tartarus for a correct file.",
              file=sys.stderr)
        return 1
    print(f"Item names loaded: {len(materials)} items.")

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

    # Step 5: download now and every few hours. Each pull prints its result.
    def after_pull(new_prices, status):
        """Called after every pull attempt. In Step 2 this also hands the data to /mat."""
        print(f"[{utc_now():%Y-%m-%d %H:%M} UTC] Pull done. " + describe(new_prices, status))

    every = config["prices"]["pull_every_hours"]
    print(f"Downloading prices now, then every {every} hours. Press Ctrl+C to stop.")
    try:
        asyncio.run(prices.run_price_updater(
            config, PRICES_PATH, STATE_PATH, state, after_pull, utc_now
        ))
    except KeyboardInterrupt:
        print("Fauna stopped.")
    return 0


# This runs only when you start Fauna with `python -m fauna`, not when tests import this file.
if __name__ == "__main__":
    sys.exit(main())
