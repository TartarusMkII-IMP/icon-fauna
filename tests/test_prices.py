"""Tests for the price data: reading it, lookups, the 10% math, the status flag and safe downloads.

No internet is used: downloads are faked with small functions that return sample content or fail.
"""

import asyncio
import json
from datetime import datetime, timedelta, timezone

import pytest

from tests.conftest import FIXTURES
from fauna import prices
from fauna.prices import (
    FAILED, HEALTHY, STALE, PriceFileError, compute_status, download_prices, find_entry,
    has_trades, is_stale, parse_prices, parse_timestamp, pull_once, target_production,
)

SAMPLE = (FIXTURES / "sample_all.json").read_bytes()
# The sample data's newest Timestamp is about 2026-12-06 07:01 UTC.
FRESH_TIME = datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc)
CONFIG = {"prices": {"source_url": "https://example.invalid/all.json", "stale_after_days": 2}}


def fake_fetch(content: bytes):
    """Make a pretend download that returns the given content."""
    async def fetch(url):
        return content
    return fetch


async def failing_fetch(url):
    """A pretend download that fails, like a lost connection."""
    raise ConnectionError("no route to host")


# --- Reading the file -------------------------------------------------------

def test_real_all_json_parses():
    """The full real copy Tartarus provided has the expected shape: 369 items x 6 markets."""
    data = parse_prices((FIXTURES / "all.json").read_bytes())
    assert len(data.entries) == 2214
    assert data.newest_timestamp.date().isoformat() == "2026-12-06"


def test_sample_lookup_with_trades():
    data = parse_prices(SAMPLE)
    entry = find_entry(data, "rat", "ic1")  # lowercase works
    assert entry["VWAP7D"] == 229.88
    assert entry["Traded7D"] == 572769
    assert entry["AverageTraded7D"] == 81824.14
    assert has_trades(entry)


def test_other_market():
    entry = find_entry(parse_prices(SAMPLE), "RAT", "NC1")
    assert entry["VWAP7D"] == 235.59


def test_null_values_mean_no_trades_not_zero_price():
    entry = find_entry(parse_prices(SAMPLE), "AAR", "CI1")
    assert entry["VWAP7D"] is None
    assert not has_trades(entry)


def test_zero_volume_means_no_trades():
    entry = {"VWAP7D": 100, "Traded7D": 0, "AverageTraded7D": 0}
    assert not has_trades(entry)


def test_missing_entry_on_a_market():
    assert find_entry(parse_prices(SAMPLE), "RAT", "CI2") is None


def test_target_is_ten_percent_to_two_decimals():
    assert target_production(81824.14, 0.10) == 8182.41
    assert target_production(1.71, 0.10) == 0.17


@pytest.mark.parametrize("raw, message", [
    (b"<html>not json</html>", "not valid JSON"),
    (b"{}", "not a non-empty list"),
    (b"[]", "not a non-empty list"),
    (b'[{"MaterialTicker": "RAT"}]', "missing"),
])
def test_bad_files_are_rejected(raw, message):
    with pytest.raises(PriceFileError, match=message):
        parse_prices(raw)


# --- Status flag ------------------------------------------------------------

def test_stale_check():
    newest = parse_timestamp("2026-12-06T07:01:10.529Z")
    assert not is_stale(newest, newest + timedelta(days=1), 2)
    assert not is_stale(newest, newest + timedelta(days=2), 2)  # exactly 2 days: not yet
    assert is_stale(newest, newest + timedelta(days=2, minutes=1), 2)


def test_three_status_flags():
    newest = parse_timestamp("2026-12-06T07:01:10.529Z")
    assert compute_status(True, newest, newest + timedelta(hours=6), 2) == HEALTHY
    assert compute_status(True, newest, newest + timedelta(days=3), 2) == STALE
    assert compute_status(False, newest, newest + timedelta(hours=6), 2) == FAILED
    assert compute_status(None, None, newest, 2) == FAILED  # no copy at all yet


# --- Safe download and swap -------------------------------------------------

def test_good_download_replaces_the_copy(tmp_path):
    destination = tmp_path / "prices.json"
    destination.write_text("old copy", encoding="utf-8")
    data = asyncio.run(download_prices("url", destination, fake_fetch(SAMPLE)))
    assert destination.read_bytes() == SAMPLE
    assert len(data.entries) == 6
    assert not (tmp_path / "prices.json.download").exists()


@pytest.mark.parametrize("fetch", [failing_fetch, fake_fetch(b'{"half": "a file'), fake_fetch(b"[]")])
def test_failed_or_broken_download_leaves_old_copy_alone(tmp_path, fetch):
    destination = tmp_path / "prices.json"
    destination.write_bytes(SAMPLE)
    with pytest.raises(Exception):
        asyncio.run(download_prices("url", destination, fetch))
    assert destination.read_bytes() == SAMPLE  # untouched
    assert not (tmp_path / "prices.json.download").exists()


def test_pull_once_success_is_healthy(tmp_path):
    state = {"last_pull_ok": None, "last_pull_time": None, "status": None}
    data, status = asyncio.run(
        pull_once(CONFIG, tmp_path / "prices.json", state, FRESH_TIME, fake_fetch(SAMPLE)))
    assert status == HEALTHY
    assert state["last_pull_ok"] is True
    assert state["last_pull_time"] == FRESH_TIME.isoformat()


def test_pull_once_failure_keeps_old_data_and_logs(tmp_path, caplog):
    path = tmp_path / "prices.json"
    path.write_bytes(SAMPLE)
    state = {"last_pull_ok": True, "last_pull_time": None, "status": None}
    data, status = asyncio.run(pull_once(CONFIG, path, state, FRESH_TIME, failing_fetch))
    assert status == FAILED
    assert data is not None and len(data.entries) == 6  # /mat can keep using the old copy
    assert "Price pull" in caplog.text and "failed" in caplog.text


def test_pull_once_success_but_old_data_is_stale(tmp_path):
    state = {"last_pull_ok": None, "last_pull_time": None, "status": None}
    later = FRESH_TIME + timedelta(days=5)
    _, status = asyncio.run(
        pull_once(CONFIG, tmp_path / "prices.json", state, later, fake_fetch(SAMPLE)))
    assert status == STALE


def test_every_ticker_in_the_real_prices_has_a_name():
    """Cross-check: each ticker in the real all.json is in Tartarus's materials.csv."""
    from tests.conftest import PROJECT_DIR
    from fauna.names import load_materials
    materials = load_materials(PROJECT_DIR / "data" / "materials.csv")
    data = json.loads((FIXTURES / "all.json").read_bytes())
    assert {entry["MaterialTicker"] for entry in data} <= set(materials)


def test_updater_pulls_saves_state_and_reports(tmp_path, monkeypatch):
    """The 6-hour loop: pull, save state.json, report, then wait. We stop it at the first wait."""
    class StopLoop(Exception):
        pass

    async def stop_instead_of_waiting(seconds):
        assert seconds == 6 * 3600  # it waits pull_every_hours
        raise StopLoop

    monkeypatch.setattr(prices.asyncio, "sleep", stop_instead_of_waiting)
    config = {"prices": dict(CONFIG["prices"], pull_every_hours=6)}
    state = {"last_pull_ok": None, "last_pull_time": None, "status": None}
    reports = []
    with pytest.raises(StopLoop):
        asyncio.run(prices.run_price_updater(
            config, tmp_path / "prices.json", tmp_path / "state.json", state,
            lambda data, status: reports.append(status), lambda: FRESH_TIME, fake_fetch(SAMPLE)))
    assert reports == [HEALTHY]
    assert json.loads((tmp_path / "state.json").read_text())["status"] == HEALTHY
