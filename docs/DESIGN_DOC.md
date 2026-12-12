# Fauna design document

**What this is:** the reference description of Fauna, the ICON community's Discord bot: what she does,
how she is built, and why. It describes version 1.0 as it was actually built.

| | |
|---|---|
| Bot | Fauna |
| Owner | Tartarus (GitHub: TartarusMkII-IMP), for the ICON community |
| Version described | 1.0 |
| Status | All 1.0 features built and merged into `main` (2026-12-06). 140 automated tests pass. The live checks on Tartarus's PC (`docs/MANUAL_TESTS.md`, B1 to B30) have not been run yet. Not deployed to ICON yet. |
| Last updated | 2026-12-12 |

**How the documents fit together**

- This file: what Fauna is and why. Read this first to understand her.
- `docs/BUILD_BRIEF.md`: the build specification for the current build round (now 1.1). Each round gets
  a new brief that replaces the last; the 1.0 brief is in the Git history (commit `acdcb89`). If this
  file and the brief disagree about what is being built, the brief wins (see `CLAUDE.md`), and this file
  is corrected when the step is done.
- `docs/TRIGGERS_GUIDE.md`: how to add word triggers and replies by hand.
- `docs/MANUAL_TESTS.md`: the live checks Tartarus runs on his PC. `docs/FIRST_RUN.md`: the guide for the
  first run on that PC.
- `config.example.toml`: the settings template, including every phrase Fauna says.
- Plans for later versions are not in this file except for a short pointer in section 16.

---

## 1. Summary

Fauna is a private Discord bot for the ICON community in the MMO Prosperous Universe (PrUn). She:

- welcomes new members in the welcome channel,
- answers `/mat` price and volume lookups, using a downloaded copy of the refined-prices data,
- reacts to a few trigger words,
- gives moderators a few commands to check her price data and switch her features on and off,
- warns moderators when her price data has a problem.

**What she is not**

- **Not AI.** No language models, no free-form understanding. She is a plain bot that presents a
  sci-fi AI persona.
- **Not public.** She is built for the one ICON server, which Tartarus controls. No invite-for-anyone,
  no Discord verification, no public privacy policy.
- **She never sends direct messages (DMs).** She only posts in server channels and replies to commands
  (an "ephemeral" reply, which only the person who ran the command can see, is not a DM).

**Audience:** everyone in the ICON Discord, including new members arriving for the first time. One
server; the expected number of users is not known and does not matter for 1.0.

## 2. Features at a glance

| Feature | How it starts | Who can use it | Reply visible to |
|---|---|---|---|
| Welcome post (3.1) | a member joins | automatic | everyone in the welcome channel |
| `/mat [ticker] [market]` price lookup (3.2) | slash command | everyone | everyone (cooldown notice: only the person) |
| `/faunastatus`, `/faunapull`, `/faunatoggle` (3.3) | slash commands | `@moderator` role | only the moderator |
| Health alerts (3.4) | after each price pull | automatic | everyone who can see the admin channel |
| `/faunasay [channel] [text]` (3.5) | slash command | owner only | the chosen channel |
| `/faunacredits` (3.6) | slash command | everyone | everyone |
| `/faunahelp` (3.7) | slash command | everyone (moderators and the owner see more) | only the person |
| Word triggers (3.8) | any message | automatic | everyone in the channel |

All command names are lowercase because Discord requires it. Every feature except the health alerts
has an on/off switch (see 3.3). A switched-off command answers "This function is currently disabled."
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
- **Failure messages** (public, plain text):
  - Ticker in neither the item list nor the price data: `Unknown ticker. Please try again.`
  - Known ticker, but no entry on that market: `Failed lookup: no entry for CMK.IC1.`
    (CMK is a real example: it is in the item list but has no price entries.)
  - No price data downloaded yet: `Failed lookup: price data has not been downloaded yet.`
- **Cooldown:** 20 seconds per person (config). Too soon gets an ephemeral reply:
  `Please wait 12 more seconds before using /mat again.` The timers are kept in memory only and forget
  each person once their cooldown is over.
- Works in every channel where the person can use commands.

### 3.3 Moderator commands

Moderators are members with the `@moderator` role (`[roles] moderator`). Anyone else gets
`Sorry, this command is for moderators only.` All replies are ephemeral (only the moderator sees them).

- **`/faunastatus`:** shows the price data status (healthy, stale or failed), the time and age of the
  newest data, the last pull's time and whether it worked, and every feature switch, e.g.
  `welcome on · mat on · triggers on · …`. Times are shown in the reader's local time.
- **`/faunapull`:** downloads fresh price data now. Replies `I am pulling fresh price data now…`, then
  `Pull finished. My price data status: healthy.` It has one shared 20-second cooldown for all
  moderators together, because the download is shared. It still works while the scheduled pull is
  switched off, so moderators can always pull by hand.
- **`/faunatoggle [feature] [on/off]`:** the feature is picked from a dropdown: `welcome`, `mat`,
  `triggers`, `faunasay`, `faunacredits`, `faunahelp`, `pricepull`. Replies e.g. `welcome is now off.`
  Switches are saved and survive a restart. Every feature starts switched on.
  - Switching off `pricepull` stops the scheduled 6-hourly downloads, and with them the failed-pull
    alerts.
  - The moderator commands themselves cannot be switched off.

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

- **Everyone** gets one message, `Commands`, listing `/mat`, `/faunacredits` and `/faunahelp`, each with
  a one-line description and, where useful, an example (e.g. `/mat rat nc1`).
- **Moderators** also get a second, separate message, `Moderator commands`: the public commands plus
  `/faunastatus`, `/faunapull` and `/faunatoggle`. It is sent as a follow-up, so it never replaces the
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
- On each message in the server: bots (including Fauna) are ignored. Triggers are checked from top to
  bottom, and **only the first match fires**, once per message.
- **Matching ignores capitals and also matches inside longer words** ("Faunas" matches "fauna"). This is
  on purpose: triggers are for fun, so the odd misfire is fine.
- One response is picked at random from that trigger's reactions and messages together.
- **Text replies** share a cooldown per channel (15 seconds, config). **Reactions** have no cooldown.
- Starting triggers:
  - "fauna": 👀 reaction.
  - "insitor": a reaction with the ICON logo server emoji, `<:ICLOGO:1526856504924307567>` (the name
    `ICLOGO` is still to be confirmed, see section 15).
- No text replies are configured yet. The feature supports them; Tartarus will add wording later.
- If a reaction or reply fails (for example a server emoji from a server Fauna is not in), the error log
  records the trigger name, the emoji or text, and Discord's reason. Fauna keeps running.
- Fauna reads the message text to check it, but stores none of it.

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
- **Roles in ICON (decided 2026-12-12):** Fauna gets the normal moderator role and a custom moderator
  role. Together they give her many permissions, but nothing dangerous and nothing Tartarus could not
  clean up. The moderator role is also what lets her post in the admin channel. The permission list
  above is what her own code needs; anything more comes from these roles. In the test server she only
  needs a role that can post in the alerts channel.
- **Gateway intents:** server information and messages, plus two privileged ones that must be switched on
  in the developer portal: **Server Members** (to see people join) and **Message Content** (to read
  messages for word triggers). Discord only requires approval for these at 100+ servers.
- **Role hierarchy:** not a concern, because Fauna manages no roles and changes no nicknames.
- **Slash commands** are registered to the one server only ("guild-scoped"), so changes show up at once.
  The server ID is in config, so switching between the test server and ICON is a config edit.
- **Mentions:** by default nothing Fauna posts can ping anyone. Only the welcome post (the new member) and
  `/faunasay` (as typed) are allowed to.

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

## 7. What Fauna stores, and what she does not

The rule is "store almost nothing". She keeps only:

- `data/prices.json`: the price copy.
- `data/state.json`: the status flag, the last download's time and result, each feature's on/off switch,
  and whether the stale notice was already posted. Nothing else is allowed into it.
- `logs/errors.log`: errors only, kept forever (no rotation). Never the token, never member information.
- In memory only, lost on restart: the cooldown timers (they hold a user or channel ID briefly and forget
  it when the cooldown ends).

She does **not** store message content, member lists, names of people she welcomed or answered, or command
history. Because nothing per-person is kept, there is nothing to delete or export for a member.

None of these files are uploaded to GitHub (they are in `.gitignore`).

## 8. Architecture and settings

- **Language and libraries:** Python 3.12 or newer (tested on 3.12 and 3.13), `discord.py` 2.7.1 for
  Discord, `pytest` 9.2.0 for tests. Versions are pinned in `requirements.txt`. The download uses
  `aiohttp`, which comes with discord.py.
- **One program:** `python -m fauna` starts everything. The 6-hourly price download runs inside the bot as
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
  fauna/features/        one file per feature: welcome, mat, admin, alerts, say, credits, help, triggers
  tests/                 automated tests (tests/fixtures/all.json is a real downloaded copy)
  data/materials.csv     item names (committed)
  data/CREDITS.md        data credits (committed)
  config.example.toml    settings template (committed, no secrets)
  ```

- **Each feature is its own module,** so features can be added or removed without touching the rest.
- **Testable by design:** every feature file has plain functions that make the decisions (no Discord
  inside) and a small Discord part that gathers inputs and sends the result. That is what lets the cloud
  tests check almost everything without connecting to Discord.
- **Settings (`config.toml`):** one file, edited by hand, in labeled sections: `[discord]` (token, server
  ID), `[channels]`, `[roles]`, `[users]`, `[prices]` (source, pull interval, stale limit, default market,
  target share), `[cooldowns]`, `[credits]`, `[phrases.*]` (all wording, per feature), and `[[triggers]]`
  at the end. Changes take effect after a restart.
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
- No other keys are needed: refined-prices is a public file.
- The GitHub repository is private.
- Access: only Tartarus has the developer portal, the GitHub repository and the machine Fauna runs on.
  Other moderators only use the moderator commands in Discord.

## 10. Testing

Testing is split in two:

- **Cloud tests (Part A),** run by Claude in the cloud sandbox while building: 140 automated tests
  (`python -m pytest`) with sample data, fake clocks and fake Discord objects, plus a start-up run. They
  cover the data logic and the decisions of every feature. They passed on Python 3.12 and 3.13.
  The sandbox cannot reach Discord or refined-prices, so it never runs the live bot.
- **PC tests (Part B),** run by Tartarus on his own PC with the test bot in the test server:
  `docs/MANUAL_TESTS.md`, items B1 to B30, grouped by feature. `docs/FIRST_RUN.md` is the step-by-step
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
  (section 6), invite the live bot with the same permissions, give it a role that can post in the admin
  channel, and adjust Carl-bot's existing welcome message so new members are not welcomed twice.
- **Rollback:** the code is on GitHub, so a broken update can be undone by going back to an earlier
  version.
- **Health checks:** no outside monitoring. Tartarus checks that Fauna shows as online and answers. A
  process manager on the server should restart her after a crash (to settle with the friend).

## 12. Maintenance and support

- Players report problems and requests to Tartarus directly; Fauna handles none of it.
- Dependencies are pinned. Every few months, or when something breaks, upgrade one library at a time with
  Claude, run the cloud tests, then the PC tests.
- No metrics, since no command history is kept.
- **Backups:** none needed beyond GitHub (decided 2026-12-12). Nothing Fauna stores is precious: the
  price copy downloads again and the feature switches are quick to set again.
- Git history on GitHub serves as the change record. Fauna does not show a changelog.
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
| Fauna's roles give her more than her code needs (moderator plus custom moderator role) | Low | Medium | Accepted on purpose: the roles hold nothing dangerous or that Tartarus could not clean up; her code only uses the six permissions in section 6 |
| refined-prices stops updating, changes format, or goes away | Medium | High: /mat has no fresh data | Last good copy stays in use; stale warning and admin alerts; a broken download is rejected; "Failed lookup" names what is missing; ask razenpok. Switching to FIO would need a redesign |
| Discord API or policy change | Low | Medium | Pinned versions; slash commands only; no DMs; upgrade one library at a time with the tests |
| Abuse or spam of features | Low | Low | 20-second /mat cooldown; moderator switches; triggers ignore bots and have a per-channel text cooldown |
| Hosting outage | Medium | Medium | Friend's server with auto-restart (to settle); check her online status; only ever run one copy per token |
| A /faunasay mistake (such as an unwanted @everyone) | Low | Medium | Owner only; accepted by choice with no extra checks, since deleting a message does not un-notify people |
| Maintainer time runs out | Medium | Low | Small commented code, pinned versions, tests, GitHub history; if Tartarus stops, shut Fauna down and tell members |

## 15. Open questions

These are not settled yet. Each says when it needs an answer.

**Before or during the PC test (from 2026-12-12)**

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

## 16. After 1.0 (not part of 1.0)

Ideas and plans for later versions are kept out of this reference until they are built:

- **Fauna 1.1** is planned in its own Claude Doc ("Fauna 1.1" plan). Its build brief is
  `docs/BUILD_BRIEF.md` (2026-12-12). Nothing in it is built yet.
- Smaller ideas go in `docs/IDEAS.md` (per `CLAUDE.md`; the file is created when the first idea is noted).

Once a 1.1 feature is built, its description moves into sections 2 and 3 of this file.

## 17. Decision log

| Date | Decision | Reasoning | Alternatives considered |
|---|---|---|---|
| 2026-12-02 | Private bot for the ICON Discord only | Tartarus controls the server; no public-bot verification or privacy policy needed | Public bot anyone can invite |
| 2026-12-02 | Named Fauna: a sci-fi AI persona, but a plain bot with no AI | Fits the theme; gentle but mechanical voice | A real AI assistant |
| 2026-12-02 | Prices come only from refined-prices, pulled to our own copy every 6 hours; no FIO calls | razenpok already pulls FIO regularly for everyone; no database lookup per command | Querying FIO directly |
| 2026-12-02 | Data is stale after 2 days: a warning on /mat plus a one-time admin notice; every failed pull alerts admins | 7-day averages don't need precision; refined-prices gaps of about 24 hours would trip a tighter limit | Stale at 24 hours |
| 2026-12-02 | /mat reply is a public embed that credits refined-prices in the footer | Visible to everyone; an embed leaves room for images later | Plain message |
| 2026-12-02 | 20-second per-person cooldown on /mat, with an ephemeral "too soon" reply | Limits spam without cluttering the channel | Global cooldown; self-deleting message |
| 2026-12-02 | No DMs: only a welcome post with an @mention in the welcome channel | Same message without Discord's rule on contacting users | Intro DM; opt-in DM button |
| 2026-12-02 | No member data kept; rejoiners get a new welcome; other bots ignored | Simplicity | A list of welcomed users |
| 2026-12-02 | Moderators get the admin commands and a switch for every feature; /faunasay is owner only | Tartarus trusts the moderators | Admin-only for everything |
| 2026-12-02 | Python, agent-written with explanatory comments, built with Claude Code | Tartarus wants to learn from the code | JavaScript (discord.js) |
| 2026-12-02 | Settings, phrases and credits text live in one config file in labeled sections; token entered by hand | Easy to find and edit; token never in the code or on GitHub | Settings inside the code |
| 2026-12-02 | Develop in Claude Code in the cloud with a separate test server and test bot; private GitHub repo; deploy later to a friend's server | Keeps ICON untouched while testing; GitHub allows rollback | Testing in a channel in ICON |
| 2026-12-02 | Word triggers moved into 1.0; only the first matching trigger fires; per-channel text cooldown | Simple enough for the first version | Parked for later |
| 2026-12-02 | Friend's server, with a shell login for deploying; OS still unknown | Enough access to deploy | Hosting elsewhere |
| 2026-12-02 | Assume permission from razenpok to use refined-prices; credit razenpok | Low load and credit given | Asking first |
| 2026-12-02 | Error log kept forever in its own file | Errors only, so it stays small | Rotating log |
| 2026-12-02 | Item names in materials.csv with exactly four columns (ticker, fio_name, readable_name, category); names and categories from ManhimOne's hand-checked list; credits outside the CSV | More accurate than our own review; the file may be shared with the community | Our own table; extra columns |
| 2026-12-02 | A build brief (`docs/BUILD_BRIEF.md`) and `CLAUDE.md` guide the build; the brief wins over this file | One precise specification for the agent | Building straight from this file |
| 2026-12-06 | /mat footer time is the embed's own timestamp, shown in each reader's local time | Discord can't convert times inside footer text, but converts the embed timestamp | A fixed UTC time in the footer text |
| 2026-12-06 | The target row on /mat is labeled just "10%" | Shorter | "Target production (10%)" |
| 2026-12-06 | The /mat market is a dropdown of the six exchange codes | No typos; shows the choices | Typed market code |
| 2026-12-06 | Moderator commands named /faunastatus, /faunapull, /faunatoggle | Chosen by Tartarus from Claude's proposal | |
| 2026-12-06 | /faunapull still works while the scheduled pull is switched off | Moderators can always pull by hand | Blocked while off |
| 2026-12-06 | The stale warning and notice are worked out from the data's age, not the status flag | During a long outage the flag says "failed", which would have hidden the warning | Using the flag only |
| 2026-12-06 | Messages others can see are in Fauna's first person, but sparingly | Fits a classic, mechanical AI | Neutral wording; frequent self-reference |
| 2026-12-06 | Triggers ignore capitals and match inside longer words | Triggers are for fun; misfires are fine | Whole words only |
| 2026-12-06 | "Insitor" gets a reaction with the ICLOGO emoji, not a posted emoji | Tartarus's choice; text replies come later | Posting the emoji as a reply |
| 2026-12-06 | The price download runs inside the bot, not as a separate job | One program to start and keep running | A separate updater process |
| 2026-12-12 | In ICON, Fauna gets the normal moderator role plus a custom moderator role | Many permissions, but nothing dangerous or that cannot be cleaned up | A minimal custom role only |
| 2026-12-12 | No backups beyond GitHub; no success criteria needed | Nothing stored is precious; a small community bot | Scheduled backups; measured goals |
| 2026-12-12 | This document rewritten from a Q&A template into a reference matching the built 1.0 | The template no longer matched what was built | Patching the old template |

## Revision history

- 2026-12-02: first version, written as a pre-planning Q&A checklist.
- 2026-12-12: rewritten as a reference document. Updated to match 1.0 as built from the build brief;
  open questions gathered in section 15; later-version plans kept out except a pointer in section 16.
