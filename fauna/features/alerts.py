"""Health alerts, posted in the admin channel (config: channels.admin).

The rules (from the build brief):
- After EVERY failed price pull: an alert. A moderator can stop these by switching off the
  scheduled pull (/faunatoggle pricepull off): while it is off, failed pulls are not announced.
- ONCE when the data first goes stale (older than prices.stale_after_days).
- ONCE when it is current again.
- Never repeat the stale notice while it stays stale, not even after a restart: whether it was
  posted is saved in data/state.json under "alerts".

Staleness is worked out from the data's own timestamps, so a feed that is down for days
(pulls failing) still produces the stale notice.

Like the other features: plain, testable functions first, the small Discord part at the bottom.
"""

import logging

from fauna import prices as prices_module
from fauna.state import feature_enabled

log = logging.getLogger("fauna")

# The names of the three alerts (also the keys of their wording in [phrases.alerts]).
PULL_FAILED, STALE, CURRENT = "pull_failed", "stale", "current"


# ---------------------------------------------------------------------------
# Part 1: plain functions
# ---------------------------------------------------------------------------

def decide_alerts(pull_ok: bool, data_stale: bool, pull_enabled: bool, alerts: dict) -> list[str]:
    """Decide which alerts to post after a pull attempt, and update the saved alert memory.

    pull_ok: did this pull work?
    data_stale: is the newest data we have older than the stale limit?
    pull_enabled: is the scheduled price pull switched on?
    alerts: the "alerts" part of the saved state. It is changed here; the caller saves it.
    Returns the alerts to post, in order.
    """
    to_post = []
    if not pull_ok and pull_enabled:
        to_post.append(PULL_FAILED)

    already_announced = alerts.get("stale_posted", False)
    if data_stale and not already_announced:
        to_post.append(STALE)
        alerts["stale_posted"] = True
    elif not data_stale and already_announced:
        to_post.append(CURRENT)
        alerts["stale_posted"] = False
    return to_post


def alert_text(alert: str, config: dict) -> str:
    """The wording of one alert, from config.toml."""
    return config["phrases"]["alerts"][alert].format(
        days=f"{config['prices']['stale_after_days']:g}")


# ---------------------------------------------------------------------------
# Part 2: the Discord part
# ---------------------------------------------------------------------------

def setup(bot) -> None:
    """Check for alerts after every pull attempt. Called once at start-up by bot.py."""

    async def after_pull(pull_ok: bool) -> None:
        """Runs after each pull (scheduled or forced): decide, save, then post."""
        data_stale = bot.prices is not None and prices_module.is_stale(
            bot.prices.newest_timestamp, bot.now_utc(), bot.config["prices"]["stale_after_days"])
        alerts = bot.state.setdefault("alerts", {})
        to_post = decide_alerts(pull_ok, data_stale, feature_enabled(bot.state, "pricepull"), alerts)
        bot.save()  # save first, so a restart never repeats a notice
        for alert in to_post:
            await bot.post_admin(alert_text(alert, bot.config))

    bot.add_pull_listener(after_pull)
