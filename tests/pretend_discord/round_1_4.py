"""Attempts Fauna's round 1.4 PC tests (F1 to F22 in docs/MANUAL_TESTS.md) in the pretend Discord.

Run it from the icon-fauna folder:
    uv run python tests/pretend_discord/round_1_4.py

It never opens token.toml, server.toml or Fauna's saved files, and changes nothing outside results/.
Everything Fauna writes goes to a temporary folder, deleted afterwards. The /mat pictures are kept in
results/ (not on GitHub), because a person or Claude has to look at them. F8 and F21 are only partly covered.
"""

import asyncio
import logging
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from pretend_discord import (EDITOR, MODERATOR, PROJECT, PretendDiscord, fresh_prices, member, redirect,
                             start_fauna, stop_fauna, write_settings)

RESULTS = Path(__file__).resolve().parent / "results"
EMOJIS = "triggers,emoji\nRAT; rations,🐀\nDW; drinking water,💧\nGRN,🌾\nALE,🍺\nBEA,🫘\nCOF,☕\n"
found = {}  # test number -> list of (passed, what was checked)
heard = []  # lines Fauna wrote in her error log


def check(test, passed, what):
    """Remember one result."""
    found.setdefault(test, []).append((bool(passed), what))


class Ears(logging.Handler):
    """Collects what Fauna writes in her error log."""

    def emit(self, record):
        """Called for every line."""
        heard.append(record.getMessage())


# --------------------------------------------------------------------------- start-up tests
def start_copy(folder, emojis=EMOJIS, without=None):
    """Start a copy of Fauna with the placeholder token, so she always stops before Discord."""
    shutil.copytree(PROJECT / "fauna", folder / "fauna", ignore=shutil.ignore_patterns("__pycache__"))
    (folder / "data").mkdir()
    shutil.copy(PROJECT / "data/materials.csv", folder / "data")
    (folder / "data/mat_emojis.csv").write_text(emojis, encoding="utf-8")
    for source, target in (("config.toml", "config.toml"), ("server.test.toml", "server.toml"),
                           ("token.example.toml", "token.toml")):
        if target != without:
            shutil.copy(PROJECT / source, folder / target)
    done = subprocess.run([sys.executable, "-B", "-m", "fauna"], cwd=folder, capture_output=True,
                          text=True, encoding="utf-8", timeout=60,
                          env={**os.environ, "PYTHONUTF8": "1"})
    return done.stdout + done.stderr


async def startup_tests(tmp):
    """F2, F3, F13 and the start-up half of F18."""
    async def run(name, **options):
        """Start one copy without making the others wait."""
        return await asyncio.to_thread(start_copy, tmp / name, **options)
    for name in ("no_token", "no_server", "emojis", "mistake"):
        (tmp / name).mkdir()
    no_token, no_server, normal, mistake = await asyncio.gather(
        run("no_token", without="token.toml"), run("no_server", without="server.toml"),
        run("emojis"), run("mistake", emojis=EMOJIS.replace("🐀", ":rat:")))
    for name, text in (("token.toml", no_token), ("server.toml", no_server)):
        check("F2", "Fauna cannot start" in text and name in text and "Copy" in text,
              f"without {name} she stops, names it and says how to make it")
    check("F13", "MAT emojis loaded: 6." in normal, "she reports 6 of 6 filled-in lines")
    check("F18", "Line 2 of mat_emojis.csv was skipped" in mistake and "MAT emojis loaded: 5." in mistake,
          "the error names the line, and she carries on with the other 5")
    listed = subprocess.run(["git", "-C", str(PROJECT), "status", "--porcelain", "--untracked-files=all"],
                            capture_output=True, text=True).stdout
    ignored = subprocess.run(["git", "-C", str(PROJECT), "check-ignore", "token.toml", "server.toml"],
                             capture_output=True, text=True).stdout.split()
    check("F3", "token.toml" not in listed and "server.toml" not in listed and len(ignored) == 2,
          "Git lists neither private file as a change")


# --------------------------------------------------------------------------- tests in the pretend Discord
async def discord_tests(tmp):
    """Everything that needs a server, members and messages."""
    people = [member(700 + n, f"Member{n}") for n in range(12)]
    mod, ed = member(502, "Mo", [MODERATOR]), member(503, "Ed", [EDITOR])
    discord = PretendDiscord([mod, ed, *people])
    discord.prices = fresh_prices()
    await discord.start()
    redirect(discord.port)

    paths = write_settings(tmp, discord.port)
    # For F6: a response from before names were kept.
    paths["archive"].write_text('[{"name": "old one", "text": "Old text"}]', encoding="utf-8")

    dates = []

    async def use(who, command, answers=1, **options):
        """Use a slash command and return what she answered.

        The dates she puts after names are collected in `dates` and taken out of the text, so the tests
        of the names work with and without them.
        """
        got = [a["body"] for a in await discord.answers(await discord.slash(who, command, **options), answers)]
        for body in got:
            part = body.get("data") or body
            if part.get("content"):
                dates.extend(re.findall(r"<t:(\d+):D>", part["content"]))
                part["content"] = re.sub(r", <t:\d+:D>", "", part["content"])
        return got

    async def fill_in(who, command, new_name, text, **options):
        """Open one of the Archive forms, send it, and return (the form, the answer's text)."""
        form, = await use(who, command, **options)
        assert form["type"] == 9, f"{command} gave no form: {form}"
        answer, = await discord.answers(await discord.submit(who, form["data"], new_name, text))
        return form["data"], answer["body"]["data"]["content"]

    async def reactions(*texts):
        """Post messages, then return the emojis she put on each, in order."""
        sent = [await discord.say(people[0], text) for text in texts]
        last = await discord.say(people[0], "fauna")  # her 👀 on this one means the others are handled
        await discord.wait(lambda e: e["method"] == "PUT" and last["id"] in e["path"], "last reaction")
        await asyncio.sleep(1)
        return [[e["path"].split("/reactions/")[1].split("/")[0] for e in discord.log
                 if e["method"] == "PUT" and f"/{message['id']}/" in e["path"]] for message in sent]

    async def picture(who, file_name, **options):
        """Use /mat and save the picture she sends."""
        first, second = await discord.answers(await discord.slash(who, "mat", **options), 2)
        png = next(iter(second["files"].values()))
        (RESULTS / file_name).write_bytes(png)
        return png, second["body"]["embeds"][0]["description"]

    _, task = await start_fauna(discord, tmp, paths, EMOJIS)
    crowd = iter(people)  # a new person for each /mat and /arch, so no cooldown gets in the way

    # F1, F20, F21
    one, line = await picture(next(crowd), "rat_ic1_first.png", ticker="rat")
    check("F1", "RAT.IC1" in line, "she comes online, and /mat rat answers with a picture")
    two, _ = await picture(next(crowd), "rat_ic1_second.png", ticker="rat")
    three, line = await picture(next(crowd), "rat_nc1.png", ticker="rat", market="NC1")
    check("F20", "RAT.NC1" in line, "both pictures arrive (colours: look at results/)")
    check("F21", one != two, "two /mat rat pictures are not the same (light: look at results/)")

    # F4 to F8
    def quiet(answer):
        """Everyone sees the answer, and it pings nobody."""
        return answer["data"]["allowed_mentions"] == {"parse": []} and not answer["data"].get("flags")
    await fill_in(ed, "archadd", "Greeting", "Hello there")
    a, = await use(next(crowd), "arch", name="greeting")
    check("F4", a["data"]["content"] == "Hello there\n-# Submitted by Ed" and quiet(a),
          "the response, then small text 'Submitted by Ed', and nobody is pinged")
    form, _ = await fill_in(mod, "archedit", "Greeting", "Hello again", name="Greeting")
    a, = await use(next(crowd), "arch", name="greeting")
    check("F5", a["data"]["content"] == "Hello again\n-# Submitted by Ed · Last edited by Mo",
          "after someone else's edit: both names")
    check("F22", len(dates) == 3 and all(abs(time.time() - int(d)) < 60 for d in dates),
          "a date after each name, and it is today's")
    dates.clear()
    a, = await use(next(crowd), "arch", name="old one")
    check("F6", a["data"]["content"] == "Old text" and not dates, "a response from before: no names")
    await fill_in(mod, "archedit", "old one", "Old text, changed", name="old one")
    a, = await use(next(crowd), "arch", name="old one")
    check("F6", a["data"]["content"] == "Old text, changed\n-# Last edited by Mo", "after an edit: only the editor")
    long = "x" * 1995
    await fill_in(ed, "archadd", "Long", long)
    a, b = await use(next(crowd), "arch", answers=2, name="long")
    check("F7", a["data"]["content"] == long and b["content"] == "-# Submitted by Ed" and not b.get("flags"),
          "1,995 characters arrive whole, with the names in a second message")
    link = "https://example.com/picture.png"
    await fill_in(ed, "archadd", "Link", link)
    a, = await use(next(crowd), "arch", name="link")
    check("F8", a["data"]["content"].startswith(link) and not a["data"].get("embeds")
          and not (a["data"].get("flags") or 0) & 4,
          "the link is sent as normal text with previews allowed (the preview itself needs Discord)")

    # F9 to F12
    await fill_in(mod, "archadd", "From Mo", "By a moderator")
    _, said = await fill_in(ed, "archedit", "From Mo", "Changed by the editor", name="From Mo")
    check("F9", "is updated" in said, "an editor can add, and edit a moderator's response")
    a, = await use(ed, "archremove", name="From Mo")
    check("F9", "is removed" in a["data"]["content"], "and remove it")
    refused = "Sorry, this command is for moderators only."
    a, = await use(ed, "faunapull")
    b, = await use(ed, "faunatoggle", feature="mat", setting="off")
    check("F10", a["data"]["content"] == b["data"]["content"] == refused, "both commands refuse an editor")
    a, b = await use(ed, "faunahelp", answers=2)
    commands = [part.split("**")[0] for part in b["content"].split("**/")[1:]]
    check("F11", a["data"]["content"].startswith("**Commands**")
          and b["content"].startswith("**Archive editor commands**")
          and commands == ["archadd", "archedit", "archremove"], "a second message with only the three commands")
    a, = await use(people[0], "archadd")
    check("F12", a["type"] == 4 and a["data"]["content"] ==
          "Sorry, this command is for moderators and Archive editors only.", "someone with neither role is refused")

    # F14 to F17
    got = await reactions("500 rat", "RAT.IC1", "500rat", "great operation, rats", "drinking water",
                          "BEA ALE GRN DW RAT COF", "fauna, rat please")
    check("F14", got[:4] == [["🐀"], ["🐀"], ["🐀"], []], "RAT emoji on the first three, none on 'great operation, rats'")
    check("F15", got[4] == ["💧"], "'drinking water' gets the DW emoji")
    check("F16", got[5] == ["🫘", "🍺", "🌾", "💧", "🐀"], "six tickers: the first five emojis, in order")
    check("F17", sorted(got[6]) == sorted(["👀", "🐀"]), "both emojis on 'fauna, rat please'")

    # F19
    await use(mod, "faunatoggle", feature="ticker-emojis", setting="off")
    got = await reactions("rat", "fauna rat")
    check("F19", got == [[], ["👀"]], "switched off: nothing on 'rat', still 👀 on 'fauna'")
    await use(mod, "faunatoggle", feature="ticker-emojis", setting="on")
    check("F19", await reactions("rat") == [["🐀"]], "switched on again: it works")
    await stop_fauna(task)

    # F18, the other half: the other emojis still work after a mistake in one line
    _, task = await start_fauna(discord, tmp, paths, EMOJIS.replace("🐀", ":rat:"))
    check("F18", await reactions("rat", "drinking water") == [[], ["💧"]], "the other emojis still work")
    await stop_fauna(task)
    await discord.stop()
    check("tools", not discord.unknown, f"Fauna asked for nothing the pretend Discord does not know {discord.unknown}")
    check("tools", all(e["auth"] in (None, "Bot fake-token") for e in discord.log), "only the fake token was used")


async def main():
    """Run both halves at the same time."""
    RESULTS.mkdir(exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="fauna-test-"))
    (tmp / "discord").mkdir()
    logging.getLogger().addHandler(Ears(logging.ERROR))
    try:
        await asyncio.gather(startup_tests(tmp), discord_tests(tmp / "discord"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


began = time.time()
problem = None
try:
    asyncio.run(asyncio.wait_for(main(), 120))
except Exception as error:  # still show what was found before it
    problem = f"{type(error).__name__}: {error}"
lines = []
for test in sorted(found, key=lambda name: (name == "tools", int(name[1:]) if name[1:].isdigit() else 0)):
    for passed, what in found[test]:
        lines.append(f"{'PASS' if passed else 'FAIL'}  {test:<5} {what}")
lines.append(f"Tests with a result: {len([t for t in found if t != 'tools'])}. Took {time.time() - began:.1f} s.")
if problem:
    lines.append(f"STOPPED EARLY: {problem}")
unexpected = [line for line in heard if "mat_emojis.csv was skipped" not in line]
lines.append(f"Unexpected lines in her error log: {unexpected or 'none'}")
text = "\n".join(lines)
print(text)
(RESULTS / "round_1_4.txt").write_text(time.strftime("%Y-%m-%d %H:%M\n") + text + "\n", encoding="utf-8")
sys.exit(1 if problem or any(not ok for rows in found.values() for ok, _ in rows) else 0)
