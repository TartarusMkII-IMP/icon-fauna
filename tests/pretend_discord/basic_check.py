"""Starts Fauna in the pretend Discord and tries a bit of everything: 19 checks in a few seconds.

Run it from the icon-fauna folder:
    uv run python tests/pretend_discord/basic_check.py

Each check names the PC tests in docs/MANUAL_TESTS.md that it resembles. It never opens token.toml,
server.toml or Fauna's saved files. Everything she writes goes to a temporary folder, deleted afterwards.
"""

import asyncio
import logging
import shutil
import sys
import tempfile
import time
from pathlib import Path

from pretend_discord import (CHANNELS, EDITOR, GUILD, MODERATOR, PretendDiscord, fresh_prices, member, posted,
                             redirect, start_fauna, stop_fauna, write_settings)

EMOJIS = "triggers,emoji\nRAT;rations,🐀\nDW;drinking water,💧\n"
results = []  # True or False for each check
heard = []  # lines Fauna wrote in her error log


def check(name, passed, detail=""):
    """Remember and show one result."""
    results.append(bool(passed))
    print(("PASS " if passed else "FAIL ") + name + (f"  -> {detail}" if detail else ""))


class Ears(logging.Handler):
    """Collects what Fauna writes in her error log."""

    def emit(self, record):
        """Called for every line."""
        heard.append(record.getMessage())


async def main(folder):
    """Start her, use her features, stop her, and start her again."""
    ana, mod, ed = member(501, "Ana"), member(502, "Mo", [MODERATOR]), member(503, "Ed", [EDITOR])
    discord = PretendDiscord([ana, mod, ed])
    discord.prices = fresh_prices()
    await discord.start()
    redirect(discord.port)
    paths = write_settings(folder, discord.port)

    async def use(who, name, /, count=1, **options):
        """Use a slash command and return her answers."""
        return [a["body"] for a in await discord.answers(await discord.slash(who, name, **options), count)]

    async def send_form(who, form, *texts, count=1):
        """Send a form she opened, and return her answers."""
        return [a["body"] for a in await discord.answers(await discord.submit(who, form["data"], *texts), count)]

    # Starting up
    bot, task = await start_fauna(discord, folder, paths, EMOJIS)
    check("D6/B3 online post, gateway login", True, f"{len(discord.commands)} commands registered")
    check("B1/B2 price pull saved and healthy", bot.state["status"] == "healthy" and paths["prices"].exists())

    # /mat
    answer, = await use(ana, "mat", typing="ticker", ticker="ra")
    names = [choice["name"] for choice in answer["data"]["choices"]]
    check("C2 autocomplete", "RAT - Basic Rations" in names, names[:3])
    thinking, picture = await discord.answers(await discord.slash(ana, "mat", ticker="rat"), 2)
    png = next(iter(picture["files"].values()))
    check("E20 thinking, then picture", thinking["body"]["type"] == 5 and png[:4] == b"\x89PNG"
          and not thinking["body"].get("data", {}).get("flags"),
          f"{len(png)} bytes, {picture['body']['embeds'][0]['description']}")
    answer, = await use(ana, "mat", ticker="rat")
    check("B8 cooldown, private", answer["data"]["flags"] == 64, answer["data"]["content"])
    answer, = await use(ed, "mat", ticker="zzz")
    check("D1 unknown ticker, private", answer["data"]["flags"] == 64, answer["data"]["content"])

    # The Archive
    answer, = await use(ana, "archadd")
    check("E7 member refused", "moderators and Archive" in answer["data"]["content"])
    form, = await use(ed, "archadd")
    check("F9 editor gets the form", form["type"] == 9, form["data"]["title"])
    answer, = await send_form(ed, form, "Greeting", "Hello @everyone")
    check("E1 form saved", answer["data"]["flags"] == 64 and paths["archive"].exists(), answer["data"]["content"])
    answer, = await use(ana, "arch", name="greeting")
    data = answer["data"]
    check("E1/E6/F4 public, signed, pings nobody", not data.get("flags") and "Submitted by Ed" in data["content"]
          and data["allowed_mentions"]["parse"] == [], repr(data["content"]))

    # Reactions
    post = await discord.say(mod, "fauna, rat please")
    for emoji in ("👀", "🐀"):
        await discord.wait(lambda r: r["method"] == "PUT" and emoji in r["path"], f"the {emoji} reaction")
    check("B25/F17 both reactions", True)

    # Reports
    form, = [a["body"] for a in
             await discord.answers(await discord.right_click(ana, "Report to moderators", post))]
    _, told = await send_form(ana, form, "Please look @everyone", count=2)
    report = (await discord.wait(posted("reports", "new report"), "the report"))["body"]
    pings = report["allowed_mentions"]
    check("E12/E15 right-click report delivered", len(report["embeds"]) == 2 and pings["parse"] == []
          and [str(r) for r in pings["roles"]] == [str(MODERATOR)]
          and told["content"].startswith("Report delivered") and told["flags"] == 64, told["content"])
    discord.fail_channels.add(CHANNELS["reports"])
    form, = await use(mod, "report")
    answers = await send_form(mod, form, "SECRET words", count=3)
    check("E17 failed delivery: told, text back, log clean", answers[2]["content"] == "SECRET words"
          and any("50013" in line for line in heard) and not any("SECRET" in line for line in heard),
          heard[-1] if heard else "nothing in the log")

    # Welcoming: a bot joins first, then a person
    await discord.send("GUILD_MEMBER_ADD", {**member(601, "RoboCop", bot=True), "guild_id": str(GUILD)})
    await discord.send("GUILD_MEMBER_ADD", {**member(600, "Newbie"), "guild_id": str(GUILD)})
    welcome = await discord.wait(posted("welcome", "<@600>"), "the welcome")
    await asyncio.sleep(0.2)
    check("B10/B11 welcome person, not bot",
          [str(u) for u in welcome["body"]["allowed_mentions"]["users"]] == ["600"]
          and not any(posted("welcome", "<@601>")(request) for request in discord.log))

    # A switch, and a restart
    answer, = await use(mod, "faunatoggle", feature="ticker-emojis", setting="off")
    check("F19 toggle", bot.state["features"] == {"ticker-emojis": False}, answer["data"]["content"])
    await stop_fauna(task)
    await discord.wait(posted("admin", "Goodbye"), "the goodbye")
    check("D7 goodbye on normal stop", True)
    bot, task = await start_fauna(discord, folder, paths, EMOJIS)
    check("B16/E10/D9 remembered after restart",
          bot.state["features"] == {"ticker-emojis": False} and list(bot.archive) == ["greeting"])
    await stop_fauna(task)
    await discord.stop()

    check("no request the pretend Discord did not know", not discord.unknown, discord.unknown or "")
    check("only the fake token was used", all(r["auth"] in (None, "Bot fake-token") for r in discord.log))


logging.getLogger().addHandler(Ears(logging.ERROR))
began = time.time()
temporary = Path(tempfile.mkdtemp(prefix="fauna-test-"))
problem = None
try:
    asyncio.run(asyncio.wait_for(main(temporary), 120))
except Exception as error:  # still show what was found before it
    problem = f"{type(error).__name__}: {error}"
finally:
    shutil.rmtree(temporary, ignore_errors=True)
print(f"{sum(results)} of {len(results)} checks passed. Took {time.time() - began:.1f} s.")
if problem:
    print(f"STOPPED EARLY: {problem}")
sys.exit(0 if all(results) and not problem else 1)
