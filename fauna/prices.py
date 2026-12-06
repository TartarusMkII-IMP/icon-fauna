"""Price data from refined-prices: download, status flag and lookups.

How it works:
- Every few hours (config: prices.pull_every_hours) Fauna downloads all.json from refined-prices.
  She never calls FIO.
- The download is checked before it is used, then swapped in for data/prices.json in one step,
  so a failed or half-finished download never damages the copy we already have.
- After every pull attempt (and at start-up) the status flag is worked out:
    failed  = the latest pull attempt failed (the old copy is still used), or there is no copy yet
    stale   = the newest entry in the copy is older than prices.stale_after_days
    healthy = otherwise
- Items with no trades in 7 days have empty (null) values. Those mean "no trades", never a price of 0.

The decisions are plain functions that take plain data (and the current time as an argument),
so they can be tested without Discord or the internet.
"""

import asyncio
import json
import logging
import os
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

log = logging.getLogger("fauna")

# The fields Fauna relies on in every entry of all.json.
REQUIRED_FIELDS = (
    "MaterialTicker", "ExchangeCode", "FullTicker",
    "VWAP7D", "Traded7D", "AverageTraded7D", "Timestamp",
)

# The three possible status values.
HEALTHY, STALE, FAILED = "healthy", "stale", "failed"


class PriceFileError(Exception):
    """Raised when downloaded price data is not in the expected shape."""


@dataclass
class PriceData:
    """A loaded price file, ready for lookups."""

    entries: dict[str, dict]          # keyed by FullTicker, e.g. "RAT.IC1"
    newest_timestamp: datetime | None  # the most recent Timestamp in the file


# ---------------------------------------------------------------------------
# Reading the price file
# ---------------------------------------------------------------------------

def parse_timestamp(text: str) -> datetime:
    """Turn a time like "2026-12-06T07:01:10.529Z" into a Python datetime (in UTC)."""
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def parse_prices(raw: bytes) -> PriceData:
    """Check raw all.json content and turn it into PriceData.

    Raises PriceFileError if it is not a JSON list of entries with the fields we need.
    This is what protects us from swapping in a broken download.
    """
    try:
        data = json.loads(raw)
    except ValueError as error:
        raise PriceFileError(f"the file is not valid JSON ({error})") from None
    if not isinstance(data, list) or not data:
        raise PriceFileError("the file is not a non-empty list of price entries")

    entries = {}
    newest = None
    for number, entry in enumerate(data, start=1):
        if not isinstance(entry, dict):
            raise PriceFileError(f"entry {number} is not a price entry")
        missing = [field for field in REQUIRED_FIELDS if field not in entry]
        if missing:
            raise PriceFileError(f"entry {number} is missing: {', '.join(missing)}")
        entries[str(entry["FullTicker"]).upper()] = entry
        if entry["Timestamp"]:
            try:
                stamp = parse_timestamp(entry["Timestamp"])
            except ValueError:
                raise PriceFileError(f"entry {number} has an unreadable Timestamp") from None
            if newest is None or stamp > newest:
                newest = stamp
    return PriceData(entries=entries, newest_timestamp=newest)


def load_price_file(path: Path) -> PriceData | None:
    """Load our local copy (data/prices.json). Returns None if there is no usable copy."""
    if not path.exists():
        return None
    try:
        return parse_prices(path.read_bytes())
    except (OSError, PriceFileError) as error:
        log.error("The local price copy %s could not be read: %s", path, error)
        return None


# ---------------------------------------------------------------------------
# Lookups and math (used by /mat in Step 2)
# ---------------------------------------------------------------------------

def find_entry(prices: PriceData, ticker: str, market: str) -> dict | None:
    """Find the entry for one item on one market, e.g. ("rat", "nc1") -> the RAT.NC1 entry."""
    return prices.entries.get(f"{ticker.strip().upper()}.{market.strip().upper()}")


def has_trades(entry: dict) -> bool:
    """True if the item traded in the last 7 days.

    Empty (null) values, or a volume of 0, mean "No trades in 7d". We never treat them as a price of 0.
    """
    values = (entry.get("VWAP7D"), entry.get("Traded7D"), entry.get("AverageTraded7D"))
    if any(value is None for value in values):
        return False
    return entry["Traded7D"] > 0


def target_production(average_daily_volume: float, share: float) -> float:
    """The target production: a share (e.g. 10%) of the estimated daily volume, to two decimals.

    Example: 81824.14 units a day at 0.10 -> 8182.41.
    """
    return round(average_daily_volume * share, 2)


# ---------------------------------------------------------------------------
# The status flag
# ---------------------------------------------------------------------------

def is_stale(newest_timestamp: datetime | None, now: datetime, stale_after_days: float) -> bool:
    """True if the newest data is older than the stale limit (or there is no data at all)."""
    if newest_timestamp is None:
        return True
    return now - newest_timestamp > timedelta(days=stale_after_days)


def compute_status(
    last_pull_ok: bool | None,
    newest_timestamp: datetime | None,
    now: datetime,
    stale_after_days: float,
) -> str:
    """Work out the status flag: "failed", "stale" or "healthy".

    - failed: the latest pull failed, or we have no price copy at all
    - stale: the newest entry is older than stale_after_days
    - healthy: otherwise
    """
    if last_pull_ok is False or newest_timestamp is None:
        return FAILED
    if is_stale(newest_timestamp, now, stale_after_days):
        return STALE
    return HEALTHY


# ---------------------------------------------------------------------------
# Downloading
# ---------------------------------------------------------------------------

async def fetch_url(url: str, timeout_seconds: float = 60) -> bytes:
    """Download a web address and return its content. Raises an error if it fails.

    Uses aiohttp, which comes with discord.py, so no extra package is needed.
    """
    import aiohttp  # imported here so the rest of this file works even without it

    timeout = aiohttp.ClientTimeout(total=timeout_seconds)
    async with aiohttp.ClientSession(timeout=timeout, trust_env=True) as session:
        async with session.get(url) as response:
            response.raise_for_status()  # turns "404 Not Found" and similar into an error
            return await response.read()


async def download_prices(url: str, destination: Path, fetch=fetch_url) -> PriceData:
    """Download all.json and swap it in for our local copy, safely.

    Steps: download -> check it (parse_prices) -> write to a temporary file -> swap it in.
    If any step fails, an error is raised and the existing copy is left exactly as it was.
    `fetch` can be replaced by a fake in tests, so no internet is needed to test this.
    """
    raw = await fetch(url)
    prices = parse_prices(raw)  # raises PriceFileError if the download is not usable

    destination.parent.mkdir(parents=True, exist_ok=True)
    temp_path = destination.with_name(destination.name + ".download")
    try:
        temp_path.write_bytes(raw)
        os.replace(temp_path, destination)  # one step: the old copy is replaced all at once
    finally:
        # If something went wrong before the swap, tidy up the temporary file.
        if temp_path.exists():
            temp_path.unlink()
    return prices


async def pull_once(config: dict, price_path: Path, state: dict, now: datetime, fetch=fetch_url):
    """Try one price pull and update the state. Returns (PriceData or None, status).

    On success the new data is returned. On failure the error is logged and the old copy
    (if any) is returned, so /mat keeps working with the last good data.
    The caller saves the state afterwards.
    """
    url = config["prices"]["source_url"]
    try:
        prices = await download_prices(url, price_path, fetch)
        state["last_pull_ok"] = True
    except Exception as error:  # any failure: network, bad file, disk...
        log.error("Price pull from %s failed: %s", url, error or type(error).__name__)
        state["last_pull_ok"] = False
        prices = load_price_file(price_path)
    state["last_pull_time"] = now.isoformat()
    newest = prices.newest_timestamp if prices else None
    state["status"] = compute_status(
        state["last_pull_ok"], newest, now, config["prices"]["stale_after_days"]
    )
    return prices, state["status"]


async def run_price_updater(config, price_path, state_path, state, on_pull, clock, fetch=fetch_url):
    """Pull prices now, then again every prices.pull_every_hours, until Fauna stops.

    After each pull it saves the state and calls on_pull(prices, status), so the rest of Fauna
    can use the new data. `clock` returns the current time (a fake one can be used in tests).
    """
    from fauna.state import save_state

    wait_seconds = config["prices"]["pull_every_hours"] * 3600
    while True:
        prices, status = await pull_once(config, price_path, state, clock(), fetch)
        save_state(state_path, state)
        on_pull(prices, status)
        await asyncio.sleep(wait_seconds)
