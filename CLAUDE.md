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
3. `docs/DESIGN_DOC.md`: the original design document, for background only. **If it disagrees with the
   brief, the brief wins.**
4. `docs/MANUAL_TESTS.md`: the live checks Tartarus runs himself (see "Testing" below).

Before starting, read the files listed below for your task, and don't read others unless you need to. Rely on these files, and do not open the design document without asking the user first. If you think you need it, say what these files don't answer.

| Working on | Read |
| --- | --- |
| Changing the design or scope | `docs/topics/overview.md`, `docs/DESIGN_DOC.md` |
| /mat, price data or health alerts | `docs/topics/mat-and-price-data.md`, `docs/topics/architecture-and-config.md` |
| Welcome post or word triggers | `docs/topics/welcome-and-triggers.md`, `docs/topics/architecture-and-config.md` |
| Moderator, owner or help commands | `docs/topics/commands-and-roles.md`, `docs/topics/architecture-and-config.md` |
| Fauna's wording or persona | `docs/topics/overview.md`, `docs/topics/architecture-and-config.md` |
| Permissions, intents, stored data or the token | `docs/topics/permissions-data-security.md` |
| Project structure, config file, logging or a new feature module | `docs/topics/architecture-and-config.md` |
| Hosting, deploying or upgrading libraries | `docs/topics/hosting-and-maintenance.md` |
| Testing | `docs/topics/testing.md`, `docs/MANUAL_TESTS.md`, `docs/FIRST_RUN.md` |
 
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
- Ask before: installing packages, deleting files, changing the structure in the brief, or pushing to
  GitHub. Reading files and running tests never needs asking.
- When the brief is ambiguous, ask a short question instead of guessing. Known open points are listed
  in the brief under "Questions to settle".
- At the end of each build step: run the tests, summarize what was built in a few sentences, commit
  with a clear message, then ask whether to push and whether to move to the next step. In the cloud,
  work that is not pushed can be lost when the session ends, so recommend pushing (to the working
  branch, never straight to `main`).
- Do not add features beyond the brief. Ideas for later go in `docs/IDEAS.md`, not in the code.
 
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
- The folder layout is in `docs/BUILD_BRIEF.md`, section 2.
 
