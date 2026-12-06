# Fauna build brief

This is the specification for building Fauna with Claude Code. It was written from the design doc
("Discord Bot Fauna Design Doc") and the decisions Tartarus made while writing it. Where this brief and
`CLAUDE.md` seem to disagree, stop and ask Tartarus.

## 0. How to work through this brief

1. Read `CLAUDE.md` first, then this whole brief, before writing any code.
2. Build the steps in section 5 **in order**. Every step has two parts:
   - **Part A (you, Claude Code):** everything you can check without the bot being connected to Discord:
     automated tests with sample data and fake objects, and a start-up run. You do Part A yourself and fix
     problems before telling Tartarus the step is done.
   - **Part B (Tartarus, together with you):** the live checks that need the bot connected to Discord.
     These are in `docs/MANUAL_TESTS.md`, grouped by step. Tartarus runs the bot on his own PC with the
     test bot's token; you never get the token and never run the live bot.
3. At the end of each step: run Part A, commit, and summarize in a few plain sentences what was built, what
   Part A proved, and which Part B items are now ready for Tartarus to try (name them by number). Then ask
   whether to push and whether to continue. Tartarus tells you the Part B results (he may paste the error
   log, which never contains the token); fix what fails.
4. Tartarus cannot read code fluently yet, so explain what you did in plain language.
5. Questions to settle (section 6) must be asked at the step where they matter, not guessed.
6. If this brief and the design doc (`docs/DESIGN_DOC.md`, a reference copy) disagree, **this brief wins**.

## 1. What Fauna is

Fauna is a private Discord bot for the ICON community in the MMO Prosperous Universe (PrUn). It welcomes
new members, answers `/mat` price and volume lookups, and reacts to a few trigger words.

**What she does (first version):**

| Feature | Who can use it |
|---|---|
| Welcome post for new members, in the welcome channel (section 4.1) | automatic |
| `/mat [ticker] [market]`: price and volume lookup (4.2) | everyone |
| `/faunahelp`: ephemeral command lists for the person's role (4.6b) | everyone (moderators get a second list) |
| `/faunacredits`: credits text (4.6) | everyone |
| Moderator commands: data age check, force price pull, feature on/off toggles (4.3) | `@moderator` role |
| `/faunasay [channel] [text]`: post as Fauna (4.5) | owner only |
| Health alerts to the admin channel (4.4) | automatic |
| Word triggers: emoji reactions and short replies (4.7) | automatic |

**Fauna never sends direct messages (DMs) to anyone.** She only posts in server channels, and replies to
commands in the server (ephemeral replies are not DMs).

- A private bot for one server (ICON). Not public, no verification, no invite-for-anyone.
- Not AI. No language models, no free-form understanding. She only runs the features below.
- Voice: gentle but mechanical, like a classic sci-fi virtual intelligence. Short, calm sentences.
  Her appearance (a virtual anthropomorphic doe with a glowing green overlay) is a profile picture
  Tartarus adds by hand later. Nothing to build for it.

## 2. Fixed technical decisions

| Topic | Decision |
|---|---|
| Language and library | Python 3.12+, `discord.py` 2.x, slash commands via `app_commands` |
| Settings | One `config.toml` (git-ignored) holding IDs, cooldowns, thresholds, phrases, credits text and the bot token placeholder. A committed `config.example.toml` has the same layout with placeholders and explanatory comments |
| Token | A placeholder in `config.toml` that Tartarus fills in by hand on his own PC; Claude Code never has it. Test bot and live bot each have their own token. Never in code, commits, logs or chat |
| Command registration | Guild-scoped to the one server (instant updates). The guild ID is in config, so the test server and ICON are swapped by editing config |
| Intents | `guilds`, `members` (privileged), `message_content` (privileged). Both privileged intents are already enabled for the test bot |
| Price data | Download `https://refined-prun.github.io/refined-prices/all.json` every 6 hours (config) to `data/prices.json`. Never call FIO. About 1.4 MB per pull |
| Storage | Only: the price copy, `logs/errors.log`, `data/state.json` (status flag and per-feature on/off), and in-memory cooldown timers. No message content, no member lists, no command history |
| Item names | `data/materials.csv`, provided by Tartarus (see section 3). Never invent or edit names |
| Logging | Errors only, to `logs/errors.log`, kept forever (no rotation). Never log the token or member information |
| Dependencies | Pinned in `requirements.txt`. Add as few as possible; ask before adding any |
| Tests | `pytest` tests for all logic that can run without Discord (section 2.1 and the Part A items in section 5). Live checks are Part B in `docs/MANUAL_TESTS.md` |
| Deployment | Not part of this brief. Development happens in Claude Code in the cloud (a Linux sandbox that starts from the GitHub repo); the live server (a friend's machine) is handled later |

Suggested layout (propose changes before making them):

```
fauna/__main__.py        starts the bot
fauna/config.py          loads config.toml, checks required keys, explains errors in plain words
fauna/prices.py          download, status flag (healthy / stale / failed), lookups
fauna/names.py           loads materials.csv
fauna/state.py           reads and writes data/state.json
fauna/bot.py             creates the client, registers features
fauna/features/          welcome.py, mat.py, admin.py, alerts.py, say.py, credits.py, help.py, triggers.py
tests/                   small automated tests for the data logic
data/materials.csv       item names (committed; four columns, see section 3.2)
data/CREDITS.md          who made the data (committed)
data/prices.json         downloaded price copy (NOT committed)
data/state.json          status flag and feature toggles (NOT committed)
logs/errors.log          error log (NOT committed)
config.example.toml      template with placeholders (committed)
config.toml              the real settings and token (NOT committed)
requirements.txt         pinned dependencies
docs/BUILD_BRIEF.md      this file
```

### 2.1 Design for testing without Discord

Claude Code works in a cloud sandbox that has no bot token and may not reach Discord, so keep the logic
separate from the Discord calls:

- Put decisions in plain functions that take plain data and return plain results, with no `discord`
  objects inside: price lookups and the 10% math, cooldown checks (pass in the current time), stale checks
  (pass in "now"), role and owner checks (pass in a list of role IDs and a user ID), trigger matching (pass
  in the text), building the embed fields and the help lists as plain data, config validation.
- The thin Discord layer (command handlers, event listeners) only gathers the inputs, calls those
  functions, and sends the result. Keep it small enough to read in a minute.
- Use a sample `all.json` (a few real-looking entries, including a null one) and a sample
  `materials.csv` under `tests/fixtures/` instead of the network.
- Fake the clock (pass the time in) instead of waiting for real cooldowns.

## 3. Data

### 3.1 Prices (`all.json`)
A JSON array. Each entry is one item on one exchange. Fields used:

- `MaterialTicker` (e.g. `RAT`), `ExchangeCode` (e.g. `IC1`), `FullTicker` (`RAT.IC1`, the lookup key)
- `VWAP7D`: 7-day volume-weighted average price
- `Traded7D`: units traded in 7 days
- `AverageTraded7D`: already `Traded7D / 7` (the estimated daily volume)
- `Timestamp`: ISO time of the entry

Items with no trades in 7 days have empty/null `VWAP7D`, `Traded7D` and `AverageTraded7D`. Treat null
(and 0 volume) as "no trades", never as a price of zero.

Exchanges: `IC1` Hortus (home, the default), `NC1` Moria, `CI1` Benten, `AI1` Antares I, `CI2` Arclight,
`NC2` Hubur.

Pull rules:
- Download to a temporary file, check that it parses as a JSON array with the fields above, then
  replace `data/prices.json` in one step. Never leave a half-written copy.
- Status flag, recomputed after every pull attempt and at startup:
  - `failed`: the latest pull attempt failed (the old copy stays in use)
  - `stale`: the newest `Timestamp` in the copy is older than `stale_after_days` (config, starting at 2)
  - `healthy`: otherwise
- `/mat` keeps working in every state, using the last good copy. If stale, it adds a warning.
- If there is no copy at all (first run, pull failed), `/mat` says: `Failed lookup` followed by
  "price data has not been downloaded yet".

### 3.2 Item names (`data/materials.csv`)
UTF-8 CSV with a header row and exactly these four columns, read **by header name**:

| Column | Meaning |
|---|---|
| `ticker` | the material ticker, e.g. `RAT`. This is the lookup key |
| `fio_name` | FIO's internal name (e.g. `rations`). Kept for matching and reference; may contain typos on purpose (e.g. `weakArtificalIntelligence`). Never "fix" it |
| `readable_name` | the in-game name players see, e.g. `Basic Rations` |
| `category` | the in-game category, e.g. `Consumables (Basic)` |

Names and categories were checked by hand by ManhimOne; tickers and `fio_name` come from FIO. There are
no comment lines in the file. If the file is missing, has other columns, or is empty: stop and ask
Tartarus. If a ticker is in the price data but not in the CSV, show the bare ticker as the name. Credit
for the data lives in `data/CREDITS.md` (create it in step 0, wording in section 4.9).

## 4. Features

All user-facing phrases below are defaults. Put every phrase in its own labeled section of `config.toml`
so Tartarus can edit them. Keep Fauna's voice: gentle, calm, slightly mechanical.

### 4.1 Welcome post
- On member join, if the feature is on and the member is not a bot, post in the welcome channel
  (`channels.welcome`). Nobody is DMed, ever.
- Text (default; `{user}` becomes an @mention of the new member, `{rules}` becomes a link to the rules
  channel, `channels.rules`):

  > Hello {user}, welcome to the Insitor Cooperative Operations Network! Our rules are here: {rules}.
  > Please remember to update your name to the correct format: [CLAN] User Name | company code. So for
  > example, [ICON] TartarusMkII | IMP. You can change your nickname by typing /nick in any channel.
  > Thanks!

- Mention only the new member (set `allowed_mentions` so nothing else can ping). No enforcement of the
  nickname format.
- Someone who leaves and rejoins gets a new welcome. Keep no list of welcomed people.

### 4.2 `/mat [ticker] [market]`
Examples: `/mat rat` (uses IC1) and `/mat rat nc1`. Public reply as an **embed**.

- `ticker` (required): free text, case-insensitive. `market` (optional): dropdown of the six exchange codes, case-insensitive; if left out it defaults to `IC1` (config value `default_market`).
- Title: the readable name (and ticker). Fields: 7-day VWAP, 7-day volume, estimated daily volume
  (`AverageTraded7D`), and **target production = 10% of the estimated daily volume** (decimal, two
  places; the 10% is a config value).
- If the item had no trades in 7 days, show `No trades in 7d` in place of the numbers.
- Footer: `Data updated via refined-prices`, plus the embed's own timestamp (that entry's `Timestamp`),
  which Discord shows after the footer in each reader's local time (decided 2026-12-06).
- If the data is stale (newest `Timestamp` older than `stale_after_days`), add a warning line to the reply
  saying the data is out of date. This is checked from the data itself, so it also shows while pulls are
  failing (decided 2026-12-06).
- Unknown ticker (in neither `materials.csv` nor the price data): `Unknown ticker. Please try again.`
- Ticker known but there is no entry on that exchange, or a needed field is missing: `Failed lookup`,
  followed by which piece of data is missing (for example "no entry for ROM.NC2").
- Cooldown: 20 seconds per person (config). If someone runs it too soon, reply with an **ephemeral**
  message saying how long to wait. If a per-person timer cannot be kept, fall back to one global timer.
- Works in every channel where the person can post.

### 4.3 Moderator commands
Moderators are members with the `@moderator` role (`roles.moderator`). Anyone else gets an ephemeral
refusal. Propose command names (lowercase) and confirm with Tartarus. Needed:

- Check the age of the price data (and show the status flag and the last pull time).
- Force a price pull now (20-second cooldown).
- Toggle each feature on or off: welcome, `/mat`, word triggers, `/faunasay`, `/faunacredits`, `/faunahelp`, and the
  scheduled price pull. Toggle state is saved in `data/state.json` and survives restarts. A disabled
  feature answers commands with a short "this function is currently disabled" message.
- Disabling the price pull also stops the failed-pull alerts.

### 4.4 Health alerts
Post to `channels.admin` (a public-view, moderators-post-only channel; Fauna will be given the moderator
role or a custom role with just the permissions she needs):

- After **every** failed pull: an alert (a moderator can disable the pull to stop these).
- **Once** when the data first goes stale. **Once** when it is current again.
- Never repeat the stale notice while it stays stale. Keep `alerts` state in `data/state.json` so a
  restart does not repeat it.

### 4.5 `/faunasay [channel] [text]`
Owner only: the user ID in `users.owner` (87596565149028352), checked on every use. The channel is chosen
with Discord's channel picker. Fauna posts the text exactly as typed, as herself. Mentions work as typed,
including `@everyone`, so set `allowed_mentions` to permit them. No extra checks and no failure handling
beyond a short ephemeral confirmation to Tartarus (Discord requires an answer within 3 seconds). Anyone
else is refused.

### 4.6 `/faunacredits`
Anyone can run it. Posts the credits text from `config.toml` (its own clearly labeled section). Placeholder
default is in section 4.9.

### 4.6b `/faunahelp`
Anyone can run it. All replies are **ephemeral** (only the person who ran it sees them).

- Everyone gets a first message listing the **public commands** (`/mat`, `/faunacredits`, `/faunahelp`),
  each with a one-line description and an example (for example `/mat rat nc1`).
- Members with the `@moderator` role (`roles.moderator`) get a **second, separate ephemeral message**
  listing the usual public commands plus the moderator-only commands. The second message must be sent as
  a follow-up so it does not replace the first. Ordinary members get only the first message.
- `/faunasay` is listed only for the owner (`users.owner`), in the moderator message or a short line of its
  own.
- Build the lists from one place in code (a table of command name, description, example, and who may
  see it) so that adding a command later means adding one row. Keep the descriptions in `config.toml`
  with the other phrases.
- The role check uses the roles Discord sends with the command. Nothing about the person is stored.
- It can be switched on/off like the other features.

### 4.7 Word triggers
- Config holds an ordered list of triggers. Each trigger has: words or phrases to match, and a list of
  responses. A response is either an emoji reaction or a posted message (server custom emojis allowed,
  by ID). One response is chosen at random.
- On each message: ignore bots (including Fauna). Check triggers in list order and fire **only the first
  match**, once per message.
- Text responses have a **per-channel cooldown** from a config variable, starting at 15 seconds.
  Emoji reactions have no cooldown.
- Starting entries: the word "Fauna" gets an eyes emoji reaction; "Insitor" gets a matching server
  emoji (Tartarus supplies the emoji ID). Adding a trigger means adding an entry to the list, nothing
  else.
- Fauna reads the text but stores none of it.

### 4.8 Permissions Fauna needs
View Channel, Send Messages, Embed Links, Read Message History, Add Reactions, Mention Everyone. No
Administrator. No role or nickname management.

### 4.9 Credits text and `data/CREDITS.md`
Placeholder `/faunacredits` text for now (Tartarus will rewrite it):

> Fauna was built for the ICON community. Price data: refined-prices by razenpok. Item names and
> categories: ManhimOne. Material list: FIO. Thank you to everyone who helped.

`data/CREDITS.md` says the same in a few lines and notes that names/categories are by ManhimOne,
tickers and FIO names come from FIO, and prices from razenpok's refined-prices. Never put credits inside
the CSV.

## 5. Build order

Stop after each step (see section 0). "Part B" items are numbered in `docs/MANUAL_TESTS.md`.

**Step 0: Project setup.**
- Check `data/materials.csv` exists with the four columns (else stop and ask).
- Create the folders and files in the suggested layout, `requirements.txt`, `config.example.toml` (with
  the test values from section 6, item 6, and a token placeholder), `data/CREDITS.md`, and extend
  `.gitignore` (add `config.toml`, `data/prices.json`, `data/state.json`, `logs/`, `.venv/`).
- *Part A:* the virtual environment installs the pinned packages; `python -m pytest` runs (even with zero
  tests); `python -m fauna` with no `config.toml` prints a plain-language error and stops.
- *Part B:* none yet.

**Step 1: Config and data pull.** `config.py`, `prices.py`, `names.py`, `state.py`. Download on startup and
on the 6-hour timer, status flag, loaders.
- *Part A:* tests for: parsing the sample prices, null values meaning "No trades in 7d", the 10% math, the
  stale check, the three status flags, name lookup with the bare-ticker fallback, `materials.csv` loading
  (and the stop-and-ask on wrong columns), config validation with clear messages, an atomic file replace (a
  failed or half-finished download leaves the old copy alone). Test the download with a fake response. If
  the sandbox can reach the real source, also try one real download; if not, say so and leave it to Part B.
- *Part B:* items B1 to B3 (run the bot against the real source, check the status flag).

**Step 2: `/mat`.** Connect to Discord with the test token (Tartarus's PC only), register guild-scoped
commands, build the embed, the failure messages and the cooldown.
- *Part A:* tests for: embed content from sample data for an item with trades and one without, the
  default market IC1, another market, unknown ticker, missing entry on an exchange, the stale warning, the
  footer text and time format, the 20-second cooldown with a fake clock, and the too-soon message.
- *Part B:* items B4 to B9.

**Step 3: Welcome post.**
- *Part A:* tests for: the welcome text with the member mention and the rules link filled in, bots
  ignored, the feature toggle off sends nothing, `allowed_mentions` only allows the new member.
- *Part B:* items B10 to B12.

**Step 4: Moderator commands and toggles.**
- *Part A:* tests for: role check passes and fails for given role lists, the data-age report text, the
  force-pull cooldown, each toggle changes and saves state, state survives a reload of `state.json`, a
  disabled feature answers with the "disabled" message.
- *Part B:* items B13 to B16.

**Step 5: Health alerts.**
- *Part A:* tests (with fake time and fake pull results) for: an alert after every failed pull, one stale
  notice when data first goes stale, no repeat while it stays stale, one recovery notice, no repeat after a
  reload of `state.json`, no alerts while the pull is disabled.
- *Part B:* items B17 to B19.

**Step 6: `/faunasay`, `/faunacredits` and `/faunahelp`.** Build `/faunahelp` last in this step so its lists
include every command that exists.
- *Part A:* tests for: owner check passes and fails, `/faunasay` builds the message and
  `allowed_mentions`, credits text comes from config, help lists for an ordinary member (one message), a
  moderator (two messages, the second never replacing the first) and the owner (`/faunasay` listed only for
  him).
- *Part B:* items B20 to B24.

**Step 7: Word triggers.**
- *Part A:* tests for: whole-word, case-insensitive matching, only the first matching trigger fires,
  bots ignored, text cooldown per channel with a fake clock, no cooldown on reactions, a random response is
  chosen from the list, an emoji failure is logged with the trigger name, the emoji ID and Discord's error
  text (use a fake failing reaction) and does not crash the bot.
- *Part B:* items B25 to B28.

**Step 8: Final pass.** Run all of Part A. Together with Tartarus, run the whole of `docs/MANUAL_TESTS.md`
(Part B). Read the error log: it should show the failures he caused and contain no token or member
information. Update `CLAUDE.md` if anything about running or testing changed.

## 6. Questions to settle (ask Tartarus at the step shown, then record the answer)

1. **`/mat` options (settled).** Tartarus decided: `/mat [ticker] [optional market]`, defaulting to IC1. Nothing to ask.
2. **Footer time (settled 2026-12-06).** Use that entry's `Timestamp` as the embed timestamp, so Discord
   shows it in each reader's local time after the footer text.
3. **Moderator command names (step 4).** Propose names and let him pick.
4. **Trigger matching (settled 2026-12-06).** Case-insensitive, and words also match inside longer words
   (it is for fun, so the odd misfire is fine). "Insitor" gets a *reaction* with the ICLOGO emoji
   (`<:ICLOGO:1526856504924307567>`; the name is to be confirmed in the live test B28). Text replies will
   be added later as config entries.
5. **Phrases (steps 2 to 7).** Show him the default wording once, in one list, before committing it.
6. **Test config (settled).** Put these values in `config.example.toml` (they are not secret; the token is):

   | Setting | Value |
   |---|---|
   | Test server (guild) ID | `544207942669303809` |
   | Welcome channel ID | `1579103935057363074` |
   | Rules channel ID | `1579103964291408002` |
   | Moderator role ID | `1579104065642569829` |
   | Owner user ID | `87596565149028352` |
   | ICON logo emoji ID (for the "Insitor" trigger) | `1526856504924307567` |
   | Admin/alerts channel ID | `1579107452396503040` |

   The token stays a placeholder. He enters it by hand in his own `config.toml` on his PC.
   Note on the emoji: a custom emoji only works if it belongs to a server Fauna is in. If it lives in the
   ICON server and not the test server, reactions in the test server may fail; log the failure (errors
   only) and tell Tartarus instead of crashing.

## 7. Never do these

- Never use or add an AI/LLM feature.
- Never DM anyone.
- Never store or log message content, member lists or command history.
- Never call FIO or any other price source.
- Never put the token anywhere except `config.toml`.
- Never commit anything listed as ignored in `CLAUDE.md`.
- Never run two copies of the bot on one token.
