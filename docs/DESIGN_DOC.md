# Fauna design document

**What this is:** the reference description of Fauna, the ICON community's Discord bot: what she does,
how she is built, and why. It is a living description of Fauna as she is now, and only of what is built.
Planned features live in the planning doc and the current build brief (section 16). For history (what changed, when, and why) see
`docs/CHANGELOG.md`.

| | |
|---|---|
| Bot | Fauna |
| Owner | Tartarus (GitHub: TartarusMkII-IMP), for the ICON community |
| History and current status | `docs/CHANGELOG.md` |

**How the documents fit together**

- This file: what Fauna is and why. Read this first to understand her.
- `docs/BUILD_BRIEF.md`: the build specification for the current build round. Each round gets a new
  brief that replaces the last; old briefs stay in the Git history.
- `docs/TRIGGERS_GUIDE.md`: how to add word triggers and replies by hand.
- `docs/CHANGELOG.md`: every change and decision, newest first. Look there for history and for the
  reasons behind anything in this file.
- `docs/MANUAL_TESTS.md`: the live checks Tartarus runs on his PC. `docs/FIRST_RUN.md`: the guide for the
  first run on that PC.
- `config.example.toml`: the settings template, including every phrase Fauna says.

**Ask Tartarus before modifying this file.** Record changes and decisions in `docs/CHANGELOG.md`, not
here.

---

## 1. Summary

Fauna is a private Discord bot for the ICON community in the MMO Prosperous Universe (PrUn). She:

- welcomes new members in the welcome channel,
- answers `/mat` price and volume lookups, using a downloaded copy of the refined-prices data,
- reacts to a few trigger words,
- lets anyone check the state of her price data (`/faunastatus`),
- gives moderators commands to pull fresh price data and switch her features on and off,
- tells the admin channel when she comes online and when she shuts down,
- warns moderators when her price data has a problem.

**What she is not**

- **Not AI.** No language models, no free-form understanding. She is a plain bot that presents a
  sci-fi AI persona.
- **Not public.** She is built for the one ICON server, which Tartarus controls. No invite-for-anyone,
  no Discord verification, no public privacy policy.
- **She never sends direct messages (DMs).** She only posts in server channels and replies to commands
  (an "ephemeral" reply, which only the person who ran the command can see, is not a DM).

**Audience:** everyone in the ICON Discord, including new members arriving for the first time. One
server; the expected number of users is not known and does not matter.

## 2. Features at a glance

| Feature | How it starts | Who can use it | Reply visible to |
|---|---|---|---|
| Welcome post (3.1) | a member joins | automatic | everyone in the welcome channel |
| `/mat [ticker] [market]` price lookup (3.2) | slash command | everyone | everyone (failure messages and cooldown notice: only the person) |
| `/faunastatus` (3.3) | slash command | everyone | only the person |
| `/faunapull`, `/faunatoggle` (3.3) | slash commands | `@moderator` role | only the moderator |
| Health alerts (3.4) | after each price pull | automatic | everyone who can see the admin channel |
| `/faunasay [channel] [text]` (3.5) | slash command | owner only | the chosen channel |
| `/faunacredits` (3.6) | slash command | everyone | everyone |
| `/faunahelp` (3.7) | slash command | everyone (moderators and the owner see more) | only the person |
| Word triggers (3.8) | any message | automatic | everyone in the channel |
| Startup and shutdown messages (3.9) | she starts or stops | automatic | everyone who can see the admin channel |

All command names are lowercase because Discord requires it. Fauna uses slash commands only. Some
features have an on/off switch (see 3.3); others, such as the moderator commands, do not. A switched-off command answers "This function is currently disabled."
(only the person sees it).

## 3. Features in detail

All wording shown here is the default. Every phrase lives in `config.toml` under a labeled
`[phrases.*]` section, so Tartarus can change it by hand and restart Fauna.

### 3.1 Welcome post

- When someone joins, Fauna posts in the welcome channel (`[channels] welcome`), mentioning the new
  member and linking the rules channel (`[channels] rules`).
- Default text (`{user}` becomes an @mention, `{rules}` a link to the rules channel):

  > Hello {user}, welcome to the Insitor Cooperative Operations Network! Our rules are here: {rules}.
  > Please remember to update your name to the correct format: [CLAN] User Name | company code. So for
  > example, [ICON] TartarusMkII | IMP. You can change your nickname by typing /nick in any channel.
  > Thanks!

  This wording is a placeholder. Tartarus will edit it by hand in `config.toml` when Fauna is deployed
  to ICON.
- The post can ping only the new member: no @everyone, no roles, nobody else.
- Bots that join are ignored. Nobody is DMed.
- The nickname format is only a reminder; Fauna does not enforce it.
- Someone who leaves and rejoins is welcomed again. Fauna keeps no list of welcomed people.
- If the channel is missing or she cannot post there, she writes it to the error log (no member details)
  and carries on.

### 3.2 `/mat [ticker] [market]`

Examples: `/mat rat` (uses IC1) and `/mat rat nc1`.

- **ticker** (required): typed freely, capitals ignored.
- **Suggestions while typing (autocomplete):** from the first letter typed, Discord shows up to 25
  matching items from `data/materials.csv`, written `TICKER - Readable name` (e.g.
  `RAT - Basic Rations`). Order: the exact ticker, then tickers starting with the text, then readable
  names starting with it, then names containing it (alphabetical by ticker within each group, no
  duplicates). Picking one fills in the ticker; members can also ignore the list and type any ticker.
  An empty box shows nothing. Suggestions use no price lookup and no cooldown, and none appear while
  `/mat` is switched off.
- **market** (optional): a dropdown of the six exchange codes (IC1, NC1, CI1, AI1, CI2, NC2). If left out,
  the default market from config is used (`IC1`).
- **The reply is a public embed** (a card with a soft green side colour):
  - Title: readable name, ticker and market, e.g. `Basic Rations (RAT) · IC1`.
  - Fields: `7-day average price (VWAP)`, `7-day volume`, `Estimated daily volume`, and `10%`
    (the target production: 10% of the estimated daily volume, two decimals). Numbers have thousands
    separators, e.g. `81,824.14`. The 10% is a config value (`target_share`).
  - Footer: `Data updated via refined-prices`, followed by the time refined-prices last updated that
    entry. Discord shows that time in each reader's own local time zone.
- **No trades in 7 days** (empty values, or a volume of 0): the numbers are replaced by
  `No trades in 7d`. An empty value is never shown as a price of 0.
- **Stale data** (the newest data is more than 2 days old): a warning line is added above the numbers:
  `⚠ Notice: this price data is more than 2 days old and may be out of date.` This is worked out from
  the age of the data itself, so it also shows while downloads are failing.
- **Failure messages** (plain text, ephemeral: only the person who typed the command sees them):
  - Ticker in neither the item list nor the price data: `Unknown ticker. Please try again.`
  - Known ticker, but no entry on that market: `Failed lookup: no entry for CMK.IC1.`
    (CMK is a real example: it is in the item list but has no price entries.)
  - No price data downloaded yet: `Failed lookup: price data has not been downloaded yet.`
- **Cooldown:** 20 seconds per person (config). Too soon gets an ephemeral reply:
  `Please wait 12 more seconds before using /mat again.` The timers are kept in memory only and forget
  each person once their cooldown is over.
- Works in every channel where the person can use commands.

### 3.3 `/faunastatus` and the moderator commands

**`/faunastatus`** (anyone can run it; `fauna/features/status.py`): shows the price data status
(healthy, stale or failed), the time and age of the newest data, the last pull's time and whether it
worked, and every feature switch, e.g. `welcome on · mat on · triggers on · …`. Times are shown in the
reader's local time.

- The reply is ephemeral (only the person who asked sees it). Everyone, moderator or not, sees the
  same report.
- **Cooldown:** 20 seconds per person (`[cooldowns] status`). Too soon gets an ephemeral reply:
  `Please wait 12 more seconds before using /faunastatus again.` Kept in memory only, like `/mat`'s.
- It cannot be switched off. Its wording is in `[phrases.status]`.

**Moderator commands** (`fauna/features/admin.py`): moderators are members with the `@moderator` role
(`[roles] moderator`). Anyone else gets `Sorry, this command is for moderators only.` All replies are
ephemeral (only the moderator sees them).

- **`/faunapull`:** downloads fresh price data now. Replies `I am pulling fresh price data now…`, then
  `Pull finished. My price data status: healthy.` It has one shared 20-second cooldown for all
  moderators together, because the download is shared. It still works while the scheduled pull is
  switched off, so moderators can always pull by hand.
- **`/faunatoggle [feature] [on/off]`:** the feature is picked from a dropdown: `welcome`, `mat`,
  `triggers`, `faunasay`, `faunacredits`, `faunahelp`, `pricepull`. Replies e.g. `welcome is now off.`
  Switches are saved and survive a restart. Every feature starts switched on.
  - Switching off `pricepull` stops the scheduled 6-hourly downloads, and with them the failed-pull
    alerts.
  - The moderator commands and `/faunastatus` cannot be switched off.

### 3.4 Health alerts

Fauna posts in the admin channel (`[channels] admin`: public to view, only moderators can post). These
are normal posts that ping nobody.

- **After every failed pull** (while `pricepull` is on):
  `⚠ Price data pull failed. I am still using the last good copy. To stop these alerts, switch off
  scheduled price pulls with /faunatoggle pricepull off.`
- **Once, when the data first goes stale:**
  `⚠ Price data is stale: the newest data is more than 2 days old. /mat replies will show a warning
  until it updates.`
- **Once, when it is current again:** `✅ Price data is current again.`
- The stale notice is never repeated while the data stays stale, even across a restart (remembered in
  `data/state.json`).
- If the admin channel cannot be found or posted in, the alert is written to the error log instead.

### 3.5 `/faunasay [channel] [text]`

- Owner only: the user ID in `[users] owner` (Tartarus, 87596565149028352), checked on every use.
  Anyone else gets `Sorry, this command is for the owner only.`
- The channel is picked with Discord's channel picker. Fauna posts the text exactly as typed, as herself.
  Then only the owner sees `Posted.`
- Mentions work as typed, including @everyone, if Fauna has the Mention Everyone permission. There are no
  extra checks: this is the owner's tool, and Tartarus checks her permissions himself.

### 3.6 `/faunacredits`

Anyone can run it. Fauna posts the credits text from `config.toml` (`[credits] text`), publicly so
everyone sees the thanks. The current text is a placeholder for Tartarus to rewrite:

> Fauna was built for the ICON community. Price data: refined-prices by razenpok. Item names and
> categories: ManhimOne. Material list: FIO. Thank you to everyone who helped.

### 3.7 `/faunahelp`

Anyone can run it. All replies are ephemeral.

- **Everyone** gets one message, `Commands`, listing `/mat`, `/faunastatus`, `/faunacredits` and
  `/faunahelp`, each with a one-line description and, where useful, an example (e.g. `/mat rat nc1`).
- **Moderators** also get a second, separate message, `Moderator commands`: the public commands plus
  `/faunapull` and `/faunatoggle`. It is sent as a follow-up, so it never replaces the
  first.
- **The owner** also sees `/faunasay`: in the moderator message if he is a moderator, otherwise in a
  short `Owner command` message of its own.
- The lists come from one table in the code (`fauna/features/help.py`), so a new command means one new
  row. A test fails if a command is ever added without a help line. The descriptions live in
  `[phrases.help]` in config.

### 3.8 Word triggers

- Triggers are listed in `config.toml` as `[[triggers]]` blocks at the end of the file. Each has a name,
  the words to look for, a list of emoji reactions and a list of text messages. Adding a trigger means
  copying a block, nothing else.
- On each message in the server: bots (including Fauna) are ignored. **Every matching trigger
  fires**, once per message.
- **Matching ignores capitals and also matches inside longer words** ("Faunas" matches "fauna"). This is
  on purpose: triggers are for fun, so the odd misfire is fine.
- Each matching trigger picks one response at random from its own reactions and messages together. All
  the reactions picked are added (the same emoji only once, and at most 20, which is Discord's limit).
  **At most one text reply** is posted per message: the one from the trigger highest in the list.
- **Text replies** share a cooldown per channel (15 seconds, config). **Reactions** have no cooldown.
- How to write triggers by hand is in `docs/TRIGGERS_GUIDE.md`.
- Starting triggers:
  - "fauna": 👀 reaction.
  - "insitor": a reaction with the ICON logo server emoji, `<:ICLOGO:1526856504924307567>` (the name
    `ICLOGO` is still to be confirmed, see section 15).
- **`{user}` in a text reply** becomes a mention of the person who wrote the message, and pings them.
  That reply can ping only that one person: @everyone, roles and other mentions in it never ping.
  Replies without `{user}` ping nobody.
- No text replies are configured: both starting triggers are reactions only, by Tartarus's choice.
  Replies can be added by hand at any time (see the guide).
- If a reaction or reply fails (for example a server emoji from a server Fauna is not in), the error log
  records the trigger name, the emoji or text, and Discord's reason. Fauna keeps running.
- Fauna reads the message text to check it, but stores none of it.

### 3.9 Startup and shutdown messages

Fauna posts in the admin channel when she comes online and when she shuts down. The posts ping nobody,
have no on/off switch, and their wording is in `[phrases.startstop]`.

- **Startup:** `I am online. All systems are ready.` Once per start, not each time Discord drops and
  restores the connection.
- **Startup after an unexpected stop:** `I am online again. My last shutdown was unexpected.` instead.
- **Shutdown:** `I am shutting down. Goodbye for now.` Posted on Ctrl+C and on the normal stop signal a
  Linux server sends. She waits at most 5 seconds for it to go out. A crash, a power cut or closing the
  window with the X gives no shutdown message.
- She knows a stop was unexpected from a `running` note in `data/state.json`: set once she is online,
  cleared on a normal stop. She cannot tell the causes apart.

## 4. Fauna's voice and look

- **Persona:** a sci-fi AI or virtual intelligence, though she is only a bot. Gentle but mechanical,
  like a classic sci-fi AI. Short, calm sentences.
- **First person, but sparing.** Any message other people can see (including the admin-channel alerts)
  is written as Fauna speaking. She says "I" only when it naturally comes up, and does not keep
  mentioning herself. Example: `⚠ Price data pull failed. I am still using the last good copy.`
- The error log (seen only by whoever runs her) is plain technical notes, not in her voice.
- **Look:** her profile picture is meant to be a virtual anthropomorphic doe with a glowing green overlay
  (the species may change). Tartarus adds it by hand in the Discord developer portal; nothing in the code.
  The `/mat` embed uses a soft green side colour to match.

## 5. Data

### 5.1 Prices (refined-prices)

- **Source:** `https://refined-prun.github.io/refined-prices/all.json`, made by razenpok. Fauna never calls
  FIO or any other price source. razenpok's service already pulls from FIO for everyone, so Fauna adds no
  load to FIO and needs no key.
- **Copy:** downloaded at start-up and then every 6 hours (config) to `data/prices.json`. About 1.4 MB per
  download, 4 a day (roughly 170 MB a month).
- **Safe download:** each download is checked (it must be a JSON list with the expected fields) and
  written to a temporary file, then swapped in all at once. A failed or broken download never damages the
  last good copy, which stays in use.
- **What's in it:** one entry per item per exchange, 2,214 entries (369 items on 6 exchanges) in the copy
  checked on 2026-12-06. Fields used: `MaterialTicker`, `ExchangeCode`, `FullTicker` (e.g. `RAT.IC1`,
  the lookup key), `VWAP7D` (7-day volume-weighted average price), `Traded7D` (units traded in 7 days),
  `AverageTraded7D` (`Traded7D / 7`, the estimated daily volume) and `Timestamp`. Items with no trades in
  7 days have empty values.
- **Exchanges:** `IC1` Hortus (ICON's home, the default), `NC1` Moria, `CI1` Benten, `AI1` Antares I,
  `CI2` Arclight, `NC2` Hubur.
- **Status flag**, worked out at start-up and after every download attempt:
  - `failed`: the latest download failed, or there is no copy at all;
  - `stale`: the newest `Timestamp` is more than 2 days old (config `stale_after_days`);
  - `healthy`: otherwise.
- The `/mat` stale warning and the stale alert are worked out from the data's age directly, so they
  appear even while the flag says `failed`.
- If refined-prices goes down, Fauna keeps using the last good copy and waits for it to come back.

### 5.2 Item names (`data/materials.csv`)

refined-prices has tickers only, so readable names come from `data/materials.csv`, which Tartarus owns.

- UTF-8, header row, exactly four columns, read by header name: `ticker` (lookup key), `fio_name` (FIO's
  internal name, typos kept on purpose, never "fixed"), `readable_name` (what players see), `category`.
- 370 items. Names and categories were checked by hand by ManhimOne; tickers and FIO names come from FIO.
- If the file is missing, empty or has other columns, Fauna stops at start-up and asks for a correct file.
  She never invents names.
- A ticker that has prices but is not in the file is shown as the bare ticker.
- Credit for the data lives in `data/CREDITS.md`, never inside the CSV, so the file can be shared with the
  PrUn community.

## 6. Permissions, intents and IDs

- **Bot permissions:** View Channels, Send Messages, Embed Links, Read Message History, Add Reactions,
  Mention Everyone. Nothing else, and no Administrator. Permission number for the invite link: `216128`.
- **Scopes** for the invite link: `bot` and `applications.commands`.
- **Roles:** Fauna must be given the permissions she needs: the list above, plus permission to post in
  the admin channel. Which roles give her those is Tartarus's call, made by hand in each server.
- **Gateway intents:** server information and messages, plus two privileged ones that must be switched on
  in the developer portal: **Server Members** (to see people join) and **Message Content** (to read
  messages for word triggers). Discord only requires approval for these at 100+ servers.
- **Role hierarchy:** not a concern, because Fauna manages no roles and changes no nicknames.
- **Slash commands** are registered to the one server only ("guild-scoped"), so changes show up at once.
  The server ID is in config, so switching between the test server and ICON is a config edit.
- **Mentions:** by default nothing Fauna posts can ping anyone. Only the welcome post (the new member),
  `/faunasay` (as typed) and word-trigger replies that use `{user}` (the message's author) are
  allowed to.

**IDs.** These live in `config.toml`; the template holds the test server's.

| Setting | ICON (live) | Test server |
|---|---|---|
| Server (guild) | not recorded yet (section 15) | 544207942669303809 |
| Welcome channel | 1523593036578295870 (#welcome-mat) | 1579103935057363074 |
| Rules channel | 1523592383667900446 (#rules) | 1579103964291408002 |
| Admin/alerts channel | 1523600334793216070 (#admin-discussion-public) | 1579107452396503040 |
| Moderator role | 1524648130656731268 | 1579104065642569829 |
| Owner user | 87596565149028352 | 87596565149028352 |
| ICON logo emoji | 1526856504924307567 (lives in the ICON server) | same |

## 7. What Fauna stores

Fauna may store what her features need. She must **never** store the bot token or other sensitive
information (such as personal details about members); ask Tartarus if unsure what counts. Today she
keeps:

- `data/prices.json`: the price copy.
- `data/state.json`: the status flag, the last download's time and result, each feature's on/off switch,
  whether the stale notice was already posted, and whether she is running (to notice an unexpected stop).
- `logs/errors.log`: errors only, kept forever (no rotation). Never the token, never member information.
- In memory only, lost on restart: the cooldown timers (they hold a user or channel ID briefly and forget
  it when the cooldown ends).

Today she does not store message content, member lists, names of people she welcomed or answered, or command
history. Because nothing per-person is kept, there is nothing to delete or export for a member.

None of these files are uploaded to GitHub (they are in `.gitignore`).

## 8. Architecture and settings

- **Language and libraries:** Python 3.12 or newer (tested on 3.12 and 3.13), `discord.py` 2.7.1 for
  Discord, `pytest` 9.2.0 for tests. The tool `uv` installs them: `pyproject.toml` lists what Fauna
  needs, and `uv.lock` holds the exact version of every package. The download uses
  `aiohttp`, which comes with discord.py.
- **One program:** `uv run python -m fauna` starts everything. The 6-hourly price download runs inside the bot as
  a background task (the original plan of a separate updater job was not needed). Only one copy may run
  per token, or every command is answered twice. One server, so no sharding.
- **Layout:**

  ```
  fauna/__main__.py      starts Fauna, with plain-language start-up checks
  fauna/bot.py           the Discord connection; plugs in each feature; runs the price download
  fauna/config.py        loads and checks config.toml
  fauna/prices.py        download, status flag, lookups, the 10% math
  fauna/names.py         loads materials.csv
  fauna/state.py         reads and writes data/state.json
  fauna/features/        one file per feature: welcome, mat, admin, status, alerts, startstop, say, credits, help, triggers
  tests/                 automated tests (tests/fixtures/all.json is a real downloaded copy)
  data/materials.csv     item names (committed)
  data/CREDITS.md        data credits (committed)
  pyproject.toml         the Python version and packages Fauna needs
  uv.lock                exact version of every package (written by uv, never by hand)
  config.example.toml    settings template (committed, no secrets)
  docs/                  brief, change log, manual tests, guides
  ```

- **Each feature is its own module** under `fauna/features/`, so features can be added or removed
  without touching the rest.
- **Other bots, and Fauna herself, are ignored everywhere.**
- **Testable by design:** every feature file has plain functions that make the decisions (no Discord
  inside) and a small Discord part that gathers inputs and sends the result. That is what lets the cloud
  tests check almost everything without connecting to Discord.
- **Settings (`config.toml`):** one file, edited by hand, in labeled sections: `[discord]` (token, server
  ID), `[channels]`, `[roles]`, `[users]`, `[prices]` (source, pull interval, stale limit, default market,
  target share), `[cooldowns]`, `[credits]`, `[phrases.*]` (all wording, per feature), and `[[triggers]]`
  at the end. Changes take effect after a restart. Settings, IDs, cooldowns, thresholds, phrases and the
  credits text are never hard-coded.
- **Config check at start-up:** Fauna lists every missing or wrong setting at once in plain words and
  stops. She also explains, and stops, if the token is still the placeholder, Discord rejects it, the
  intents are off, Discord cannot be reached, or she cannot register her commands in the server.
- **Errors:** anything that fails while running (a post, a download, a reaction) is logged and never
  crashes her.

## 9. Security

- **The bot token is a secret.** It lives only in `config.toml` on the machine that runs Fauna, which is
  never uploaded. It is never in code, commits, logs, error messages or chat, and Claude never sees it.
  The test bot and the live bot have separate tokens.
- If a token leaks: reset it in the Discord developer portal (Bot page > Reset Token) and put the new one
  in `config.toml`.
- **How the token gets in:** Tartarus copies `config.example.toml` to make `config.toml` and pastes the
  token into it himself. Claude and other agents never see or handle it; in the cloud sandbox,
  `config.toml` keeps the placeholder.
- No other keys are needed: refined-prices is a public file.
- The GitHub repository is private.
- Access: only Tartarus has the developer portal, the GitHub repository and the machine Fauna runs on.
  Other moderators only use the moderator commands in Discord.

## 10. Testing

Testing is split in two:

- **Cloud tests (Part A),** run by Claude in the cloud sandbox while building: the automated tests
  (`uv run python -m pytest`) with sample data, fake clocks and fake Discord objects, plus a start-up run. They
  cover the data logic and the decisions of every feature.
  The sandbox may not be able to reach Discord or refined-prices, and it never runs the live bot.
- **PC tests (Part B),** run by Tartarus on his own PC with the test bot in the test server:
  `docs/MANUAL_TESTS.md`, grouped by feature. `docs/FIRST_RUN.md` is the step-by-step
  guide for the first run. Claude never gets the token.

The test server has a role standing in for `@moderator`. The welcome checks need a second person to join.
After the test server, no further trial period in ICON is planned.

**Code review:** Tartarus does not read the code line by line. Claude explains each change in plain
language and runs the cloud tests; Tartarus checks the behavior himself with the PC tests.

## 11. Hosting and deployment

- **Development:** Claude Code in the cloud (a Linux sandbox that starts from the GitHub repo), so work can
  continue away from the PC. Live testing on Tartarus's Windows PC.
- **Live hosting:** server space offered by a friend, who will set up a shell login for deploying and
  editing. Meant to run 24/7. The details are open (section 15).
- **Going live in ICON:** make a `config.toml` on the server with the live bot's token and ICON's IDs
  (section 6), invite the live bot with the same permissions, give it the permissions it needs (section 6), and adjust Carl-bot's existing welcome message so new members are not welcomed twice.
- **Rollback:** the code is on GitHub, so a broken update can be undone by going back to an earlier
  version.
- **Health checks:** no outside monitoring. Tartarus checks that Fauna shows as online and answers. A
  process manager on the server should restart her after a crash (to settle with the friend).

## 12. Maintenance and support

- Players report problems and requests to Tartarus directly; Fauna handles none of it.
- Dependencies are pinned. Every few months, or when something breaks, upgrade one library at a time with
  Claude, run the cloud tests, then the PC tests.
- No metrics, since no command history is kept.
- **Backups:** none needed beyond GitHub. Nothing Fauna stores is precious: the
  price copy downloads again and the feature switches are quick to set again.
- **Change record:** every change and decision is written in `docs/CHANGELOG.md` (newest first, in plain
  words, with the reason). Git history on GitHub also keeps every edit. Fauna does not show a changelog
  to members.
- If Tartarus stops maintaining her: shut Fauna down and tell members.

## 13. Policy and licensing

- Discord's Developer Terms of Service and Developer Policy apply. Because Fauna sends no DMs, the rule
  against contacting users without permission is not a concern.
- No privacy policy or verification is needed for a private, one-server bot. Verification is only
  required at 75+ servers, and privileged intent approval at 100+.
- refined-prices has no license of its own; the refined-prun extension repository is MIT-licensed and the
  extension loads the same file. Decision: assume razenpok's permission (4 downloads a day is a tiny
  load) and credit razenpok in `/faunacredits` and `data/CREDITS.md`.

## 14. Risks

Likelihood and impact are first-pass estimates for Tartarus to adjust.

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Token leak | Low | High: someone could act as Fauna | Token only in `config.toml`, never on GitHub or in chat; private repo; reset it in the developer portal if it leaks |
| Fauna's roles give her more than her code needs | Low | Medium | Tartarus chooses her roles by hand in each server; her code only uses the permissions in section 6 |
| refined-prices stops updating, changes format, or goes away | Medium | High: /mat has no fresh data | Last good copy stays in use; stale warning and admin alerts; a broken download is rejected; "Failed lookup" names what is missing; ask razenpok. Switching to FIO would need a redesign |
| Discord API or policy change | Low | Medium | Pinned versions; slash commands only; no DMs; upgrade one library at a time with the tests |
| Abuse or spam of features | Low | Low | 20-second /mat and /faunastatus cooldowns; moderator switches; triggers ignore bots and have a per-channel text cooldown |
| Hosting outage | Medium | Medium | Friend's server with auto-restart (to settle); check her online status; only ever run one copy per token |
| A /faunasay mistake (such as an unwanted @everyone) | Low | Medium | Owner only; accepted by choice with no extra checks, since deleting a message does not un-notify people |
| Maintainer time runs out | Medium | Low | Small commented code, pinned versions, tests, GitHub history; if Tartarus stops, shut Fauna down and tell members |

## 15. Open questions

These are not settled yet. Each says when it needs an answer.

**Before or during the PC test**

1. **ICLOGO emoji name.** Is the ICON logo emoji really named `ICLOGO`? Check in live test B28. It lives in
   the ICON server, so the reaction may fail in the test server; that is expected.

**Before going live in ICON**

2. **ICON's server (guild) ID** is not recorded anywhere yet. It is needed in the live `config.toml`.
3. **The friend's server:** its operating system, how Tartarus logs in, how Fauna is installed and
   started there, and what restarts her after a crash or a reboot.
4. **The Carl-bot welcome:** how to adjust it so new members get only one welcome.
5. **Welcome text:** a placeholder for now; Tartarus edits it by hand at deployment.
6. **Credits text:** the current text is a placeholder for Tartarus to rewrite.
7. **Profile picture:** still to be made and added by hand.

**Whenever convenient**

8. **Trigger text replies:** the feature is built, but there is no wording yet.

## 16. Later plans

- **Planning doc:** plans and ideas for later live in a Claude Doc outside the repo, so they are easy to
  work on together.
- **Build brief:** each round's brief is written from the planning doc and goes in the repo as
  `docs/BUILD_BRIEF.md`. It replaces the previous brief; old briefs stay in the Git history.
- When a step is built, the builder asks Tartarus before updating this file to describe it.

## 17. History and decisions

All changes and decisions, with their reasons, are recorded only in `docs/CHANGELOG.md`. Look there for
more context.

**Ask Tartarus before modifying this file.** Record changes and decisions in `docs/CHANGELOG.md`, not
here.
