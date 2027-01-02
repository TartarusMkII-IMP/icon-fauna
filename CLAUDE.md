# Fauna (icon-fauna)

Fauna is a private Discord bot for the ICON community in the MMO Prosperous Universe (PrUn). It is a
plain bot: **no AI, no LLM calls, no free-form language understanding.** Her persona is a gentle but
mechanical sci-fi AI.

Owner: Tartarus (GitHub: TartarusMkII-IMP). He is new to coding, Git, Python and the terminal: explain
everything you do in plain language.

## Read first
1. This file.
2. `docs/BUILD_BRIEF.md`: the specification, the build order and the checks for each step. Follow it.
3. `docs/DESIGN_DOC.md`: what Fauna is, how she is built, and why (only what is built now).
   Updating it is part of every build; for any other change to it, ask Tartarus first.
4. `docs/CHANGELOG.md`: every change and decision so far, newest first. It is the only place history
   and decisions are kept; look there when you need more context.

Open `docs/MANUAL_TESTS.md` (the live checks Tartarus runs himself) when you add or list PC tests.
Open `docs/PRUNPLANNER_API.md` (a map of the PRUNplanner API) before planning or using data from that API.
If the most recent build brief and the design doc disagree, the brief wins. If unsure, ask Tartarus.

## Hard rules (never break these)
- **The bot token is private.** It lives only in `token.toml` on Tartarus's PC, which is git-ignored and not
  in the repo. He fills that file in by hand, so agents have no need to open it, edit it or ask for the
  token. It is OK if an agent happens to see the token, as long as it never ends up anywhere public or
  shared: not in code, comments, commits, pull requests, logs, error messages or Discord.
- **Never commit `token.toml`, `server.toml`, `data/prices.json`, `data/state.json`, `data/archive.json`, or
  anything in `logs/`.** `config.toml` is committed, so it must never hold a secret.
- **`config.toml` holds Tartarus's own wording.** Add the new settings a feature needs freely, but ask him
  before changing anything that is already there.
- **Do not invent item names.** `data/materials.csv` is the source of truth and Tartarus owns it.
  If it is missing or has the wrong columns, stop and ask him for it.
- **Never run Fauna in the ICON server.** Tartarus does that himself. On his PC, an agent may start her in
  the test server if he says yes first, `server.toml` points to the same server as `server.test.toml` (the
  same `guild_id`), and she is not already running. Stop her again afterwards.

## How to work with Tartarus
- Ask before: installing packages, deleting files, or changing the folder layout (below). Reading files
  and running tests never needs asking.
- Changes reach `main` only through a pull request; never push straight to `main`. On any other
  branch, you may commit, push and open a pull request without asking first. Tartarus reviews and merges.
- When in doubt, or when the brief is ambiguous, ask a short question **before** implementing. List what
  you would need to know that he has not told you.
- When you make a claim, say whether you **inferred** it or **confirmed** it (from logs, test output, the
  files, or other supporting information). Do not present a guess as a fact.
- Record every change in `docs/CHANGELOG.md` (newest first, plain words, with the reason), in the same
  commit as the change.
- Do not add features beyond the brief. If you have an idea for later, tell Tartarus in your reply so he
  can add it to the planning doc (a Claude Doc outside the repo); never put it in the code.

## End of each build step
1. Run the tests (`uv run python -m pytest`) and a start-up run.
2. Summarize in a few plain sentences what was built and what the tests proved.
3. Commit with a clear message and push to the working branch (in the cloud, work that is not pushed can
   be lost when the session ends).
4. Tell Tartarus which items in `docs/MANUAL_TESTS.md` are ready for him, and fix what he reports.
5. Update `docs/DESIGN_DOC.md` to describe what was built, in the same pull request. His request to start the
   build is the permission for this, so do not ask again.
6. Ask whether to move to the next step.

## Ending each reply
When your turn changed something, end the reply with one line: a light, then what you changed in at most
10 plain words (as Tartarus would notice it, not file names), then an emoji for the kind, then, if the
change is in a pull request, a link to it (the link does not count toward the 10 words).
- Light: 🟢 nothing works differently, 🟡 something works differently, 🔴 needs his eyes.
- Kind: 🩹 small fix, 📝 note saved, 🆕 something new, 🔧 changed how something works.
- Never make a change sound bigger or smaller than it was. If nothing changed, add no line.

## Testing
- You are not meant to have a bot token, and that is OK. You may not be able to reach Discord or the price
  source; if a connection is blocked, say so plainly and stop. Do not try to get around the network limits.
- Check everything you can without Discord: automated tests with sample data and fake objects, and a
  start-up run (Part A of each step in the brief). Keep the logic in plain functions, apart from the
  Discord calls, so this is possible. The data-logic tests do not need a connection.

## Code style
- Pin every dependency in `pyproject.toml`, and commit `uv.lock` with it (uv writes that file; never edit
  it by hand). Upgrade one library at a time, run the tests, then run the
  full test checklist.
- **Comment for a beginner.** Every module starts with a short docstring saying what it is for.
  Every function has a comment saying what it does and why, in plain language.

## Commands (cloud sandbox: Linux, starts fresh from the GitHub repo)
- Set up once per session: `uv sync` (makes `.venv` and installs the exact versions in `uv.lock`)
- Create the two private files if they are missing: `cp -n server.test.toml server.toml` and
  `cp -n token.example.toml token.toml`. Keep the placeholder token. (Git-ignored files do not exist in a
  fresh session.) Never overwrite existing ones: on Tartarus's PC they hold his real settings.
- Start-up run: `uv run python -m fauna`. With the placeholder token it runs its checks and stops. With a
  real token it connects to Discord, so follow the hard rule above first.
- Run the tests: `uv run python -m pytest`

## Folder layout
Keep this list matching the real files.

```
fauna/__main__.py      starts Fauna, with plain-language start-up checks
fauna/bot.py           the Discord connection; plugs in each feature; runs the price download
fauna/config.py        loads and checks config.toml, server.toml and token.toml
fauna/prices.py        download, status flag, lookups, the 10% math
fauna/names.py         loads materials.csv
fauna/state.py         reads and writes data/state.json
fauna/matcard.py       draws the picture that /mat answers with
fauna/fonts/           the lettering in that picture, with its licence (committed)
fauna/features/        one file per feature: welcome, mat, arch, report, admin, status, alerts, startstop, say, credits, help, triggers, matemojis
tests/                 automated tests (tests/fixtures/all.json is a real downloaded copy)
tests/pretend_discord/ tries the real Fauna against a pretend Discord, started by hand (see its README.md)
data/materials.csv     item names (committed)
data/mat_emojis.csv    which emoji belongs to which MAT; Tartarus edits it by hand (committed)
data/CREDITS.md        data credits (committed)
pyproject.toml         the Python version and packages Fauna needs
uv.lock                exact version of every package (written by uv, never by hand)
config.toml            every setting and phrase, the same for both servers (committed, no secrets)
server.test.toml       the test server's IDs (committed)
server.icon.toml       ICON's IDs (committed)
server.toml            a copy of one of those two: the server Fauna runs in (never committed)
token.example.toml     shows what token.toml looks like (committed, placeholder only)
token.toml             the bot token (never committed)
docs/                  brief, change log, manual tests, guides
```
