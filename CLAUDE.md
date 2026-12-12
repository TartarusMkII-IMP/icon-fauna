# Fauna (icon-fauna)
 
Fauna is a private Discord bot for the ICON community in the MMO Prosperous Universe (PrUn). It is a
plain bot: **no AI, no LLM calls, no free-form language understanding.** Her persona is a gentle but
mechanical sci-fi AI.
 
Owner: Tartarus (GitHub: TartarusMkII-IMP). He is new to coding and to GitHub, make sure to explain what
you are doing, and add robust comments to code.
 
## Read first
1. This file.
2. `docs/BUILD_BRIEF.md`: the full specification, the build order, and the checks for each step.
   Build strictly in that order. Do not start a step until the previous one is finished and Tartarus has
   said to continue.
3. `docs/CHANGELOG.md`: every change and decision so far, newest first.

Open `docs/MANUAL_TESTS.md` (the live checks Tartarus runs himself) when you add or list PC tests.

Do not open `docs/DESIGN_DOC.md` unless you must, and ask Tartarus first.
 
## Hard rules (never break these)
- **The bot token is a secret.** It lives only in `config.toml`, which is git-ignored. Never put a token
  in code, commits, logs, error messages, comments, or chat. Never ask Tartarus to paste it to you.
- **Never commit `config.toml`, `data/prices.json`, `data/state.json`, or anything in `logs/`.** Only
  `config.example.toml` (placeholders) is committed.
- **Price data comes only from refined-prices** (`https://refined-prun.github.io/refined-prices/all.json`),
  downloaded to a local copy. Fauna never calls FIO.
- **Store almost nothing.** Allowed: the price copy, the error log, the data status flag, and each
  feature's on/off state. Do not store message content, member lists, or command history.
- **Ignore other bots, and herself,** everywhere.
- **Run only one copy of the bot per token.** A second copy answers every command twice.
- **Do not invent item names.** `data/materials.csv` is the source of truth and Tartarus owns it.
  If it is missing or has the wrong columns, stop and ask him for it.
 
## How to work with Tartarus
- Explain things in plain language. Assume he has never used Git, Python or a terminal before.
- Ask before: installing packages, deleting files, changing the structure in the brief, or pushing
  straight to `main`. Reading files and running tests never needs asking.
- Changes reach `main` only through a pull request; never push straight to `main`. On any other
  branch, you may commit, push and open a pull request without asking first. Tartarus reviews and
  merges.
- When the brief is ambiguous, ask a short question instead of guessing. Known open points are listed
  in the brief under "Questions to settle".
- Record every change in `docs/CHANGELOG.md` (newest first, plain words, with the reason), in the same
  commit as the change.
- At the end of each build step: run the tests, summarize what was built in a few sentences, commit
  with a clear message, push to the working branch (in the cloud, work that is not pushed can be lost
  when the session ends), then ask whether to move to the next step.
- Do not add features beyond the brief. Ideas for later go in `docs/IDEAS.md`, not in the code. If you add
  anything to `docs/IDEAS.md`, tell Tartarus directly in your reply, because he may not notice it otherwise.
 
## Honesty and asking questions
- When you make a claim, say whether you **inferred** it or **confirmed** it (from logs, test output, the
  files, or other supporting information). Do not present a guess as a fact.
- If more information from Tartarus would help, ask for it. Before answering, list what you would need to
  know that he has not told you.
- Always ask Tartarus a question when in doubt, **before** any implementation.
 
## Ending each reply
When your turn changed something, end the reply with one line: a light, then what you changed in at most
10 plain words (as Tartarus would notice it, not file names), then an emoji for the kind, then, if the
change is in a pull request, a link to it (the link does not count toward the 10 words).
- Light: 🟢 nothing works differently, 🟡 something works differently, 🔴 needs his eyes.
- Kind: 🩹 small fix, 📝 note saved, 🆕 something new, 🔧 changed how something works.
- Never make a change sound bigger or smaller than it was. If nothing changed, add no line.
 
## Testing
- You work in a cloud sandbox with no bot token and possibly no route to Discord. Check everything you can
  without Discord: automated tests with sample data and fake objects, and a start-up run (Part A of each
  step in the brief). Keep the logic in plain functions, apart from the Discord calls, so this is possible.
- Never run the live bot and never ask for the token. Tartarus runs the bot on his own PC with the test
  token and does the live checks in `docs/MANUAL_TESTS.md`. At the end of each step, tell him which of those
  items are ready, and fix what he reports.
 
## Code style
- Python 3.12 or newer, `discord.py` 2.x, `asyncio`. Slash commands only (`app_commands`). Command
  names are lowercase.
- Pin every dependency in `requirements.txt`. Upgrade one library at a time, run the tests, then run the
  full test checklist.
- **Comment for a beginner.** Every module starts with a short docstring saying what it is for.
  Every function has a comment saying what it does and why, in plain language.
- Each feature is its own module under `fauna/features/`, so features can be added or removed without
  touching the rest.
- Settings, IDs, cooldowns, thresholds, phrases and the credits text live in `config.toml`, in clearly
  labeled sections, so Tartarus can edit them by hand. Do not hard-code them.
- Log errors only, to `logs/errors.log`, and keep that file forever (no rotation). Never log the token
  or member information.
 
## Commands (Claude Code in the cloud: a Linux sandbox that starts from the GitHub repo)
- Set up once per session: `python3 -m venv .venv`, then `source .venv/bin/activate`, then
  `pip install -r requirements.txt`
- Run the bot: `python -m fauna`
- Run the tests: `python -m pytest`
- Git-ignored files (`config.toml`, `data/prices.json`, `data/state.json`, `logs/`) do not exist in a
  fresh cloud session. Create `config.toml` by copying `config.example.toml`, and ask Tartarus how he
  wants the bot token supplied. Never ask him to paste the token into chat.
- The sandbox may not be able to reach Discord or the price source, and the bot only runs while the
  session is open. If a connection is blocked, say so plainly and stop; do not try to get around the
  network limits. The data-logic tests do not need a connection.
- Folder layout:

  ```
  fauna/__main__.py      starts Fauna, with plain-language start-up checks
  fauna/bot.py           the Discord connection; plugs in each feature; runs the price download
  fauna/config.py        loads and checks config.toml
  fauna/prices.py        download, status flag, lookups, the 10% math
  fauna/names.py         loads materials.csv
  fauna/state.py         reads and writes data/state.json
  fauna/features/        one file per feature: welcome, mat, admin, alerts, say, credits, help, triggers
  tests/                 automated tests (tests/fixtures/all.json is a real downloaded copy)
  data/materials.csv     item names (committed)
  data/CREDITS.md        data credits (committed)
  config.example.toml    settings template (committed, no secrets)
  docs/                  brief, change log, manual tests, guides
  ```
 
