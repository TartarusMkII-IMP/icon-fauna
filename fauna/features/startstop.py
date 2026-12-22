"""Startup and shutdown messages, posted in the admin channel (config: channels.admin).

- When Fauna comes online: one message per start (not each time Discord briefly drops and restores
  the connection).
- When she is stopped normally (Ctrl+C, or a server's "please stop" signal): a goodbye.
- If her last stop was NOT normal (a crash, a power cut, the window closed with the X), the next
  startup message says so. She knows from the "running" note in data/state.json: it is set once she
  is online and cleared on a normal stop, so if it is still set at the next start, she never got to
  say goodbye. She cannot tell what the cause was; the error log may say more.

bot.py notices the normal stop and runs the stop function below.

Like the other features: plain, testable functions first, the small Discord part at the bottom.
"""


# ---------------------------------------------------------------------------
# Part 1: plain functions
# ---------------------------------------------------------------------------

def startup_text(was_running: bool, phrases: dict) -> str:
    """Pick the startup message. was_running: was the "running" note still set from last time?"""
    return phrases["started_after_unexpected"] if was_running else phrases["started"]


# ---------------------------------------------------------------------------
# Part 2: the Discord part
# ---------------------------------------------------------------------------

def setup(bot) -> None:
    """Listen for Fauna coming online and being stopped. Called once at start-up by bot.py."""
    phrases = bot.config["phrases"]["startstop"]
    online = False  # becomes True the first time she is connected and ready

    async def on_ready() -> None:
        """Runs when Fauna is ready. Discord can report this again later, so only the first counts."""
        nonlocal online
        if online:
            return
        online = True
        text = startup_text(bot.state.get("running", False), phrases)
        bot.state["running"] = True
        bot.save()
        await bot.post_admin(text)

    async def on_stop() -> None:
        """Runs on a normal stop, while she is still connected."""
        if not online:
            return  # she never came online, so there is nothing to say goodbye to
        # Save first: even if the message cannot be sent, this was a normal stop.
        bot.state["running"] = False
        bot.save()
        await bot.post_admin(phrases["stopping"])

    bot.add_listener(on_ready, "on_ready")
    bot.add_stop_listener(on_stop)
