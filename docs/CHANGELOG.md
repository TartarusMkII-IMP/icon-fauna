# Fauna change log

Every change to Fauna is recorded here: what changed, when, and why. Newest first.

**For builders:** log every change here (code, settings, wording, and documents that change how Fauna
or the build works) in the same commit, in plain words with the reason. Record Tartarus's decisions too.

## 1.4

| Date | Change | Why | PR |
|---|---|---|---|
| 2026-12-27 | New `docs/BUILD_BRIEF.md` for the 1.4 round: separate token and server files, signed Archive responses, the Archive editor role and MAT emoji reactions. It replaces the 1.3 brief, which stays in the Git history. Tartarus gave the go-ahead to build the whole round once the brief was written | It collects everything marked "Ready for a brief" in the feature plan | #29 |

## 1.3

| Date | Change | Why | PR |
|---|---|---|---|
| 2026-12-26 | The Archive's switch in `/faunatoggle` and `/faunastatus` is now called `archive` instead of `arch`. The slash commands (`/arch` and the others) keep their short names, and nothing in `config.toml` changes. If the old `arch` switch was off, the Archive is on again after this update. The design doc, the brief and PC test E9 use the new name | Tartarus noticed it during the PC tests: "arch" is only short for typing the command, and the list should say what the feature is | #28 |
| 2026-12-26 | PC tests done: Tartarus ran the 1.3 checks (E1 to E26) on his PC with the test bot in the test server, and all of them passed | The 1.3 round is finished | #28 |
| 2026-12-23 | Design doc updated (Tartarus approved) for 1.3: the Archive (new section 3.10), private reports (3.11), the `/mat` picture, the Attach Files permission, the reports channel, and what Fauna stores. The backups section now says to copy `data/archive.json` whenever Fauna moves to another machine | Keep the design doc describing Fauna as built | #27 |
| 2026-12-23 | Step 4, final pass: all 293 cloud tests pass on Python 3.12 and 3.13, and the start-up run stops at the placeholder token as expected. A 1.2 settings file is refused with a plain list of the 57 new settings to add. Cards drawn from the real price copy were compared by eye with the approved picture. The PC test list for 1.3 (E1 to E26) is complete in `docs/MANUAL_TESTS.md` | Brief section 2.4 | #26 |
| 2026-12-23 | Step 3: `/mat` answers with a picture, drawn to the design Tartarus approved, with one line of text above it. IC1 is a gold strip with an ear of wheat when it is the exchange asked for; any other is cyan. The banner tiles are different on every card. If the item has no trades on that exchange, or the picture cannot be made or sent, Fauna sends the plain card with text instead. New file `fauna/matcard.py` and new folder `fauna/fonts/` (the Chakra Petch lettering and its licence, credited in `data/CREDITS.md`). New package `pillow` 13.0.0: **run `uv sync` once.** Fauna should also get the **Attach Files** permission (new invite number `248896`). **An existing `config.toml` needs the new lines in `[phrases.mat]`.** New cloud tests; PC tests E20 to E26 added, and the older `/mat` tests now describe the picture | Brief section 2.3 | #26 |
| 2026-12-23 | Step 2: private reports. A member can send the moderators a private report with `/report`, or by right-clicking a message > Apps > "Report to moderators", which adds a copy of that message. Fauna posts it in the private reports channel and pings only the moderator role; the member gets a private confirmation, or their text back if it could not be delivered. Fauna saves nothing about reports, and the error log only names the channel and the kind of error. She refuses to start if the reports channel and the public admin channel have the same ID. New switch `report` in `/faunatoggle`. New file `fauna/features/report.py`. **An existing `config.toml` needs `[channels] reports`, `[cooldowns] report`, the `[phrases.report]` section and a new line in `[phrases.help]`.** New cloud tests; PC tests E11 to E19 added | Brief section 2.2 | #26 |
| 2026-12-23 | Step 1: the Archive. Moderators save ready-made replies from inside Discord (`/archadd`, `/archedit`, `/archremove`), and anyone can have Fauna post one (`/arch`) or list the names (`/archlist`). They are kept in the new file `data/archive.json` (names and texts only; not uploaded to GitHub). If that file is damaged, Fauna refuses to start instead of overwriting it. New switch `arch` in `/faunatoggle`; the help lists the new commands. The start-up check also catches form wording that is too long for Discord. New file `fauna/features/arch.py`; the "is this a moderator?" check in `admin.py` is now shared with it. **An existing `config.toml` needs `[cooldowns] arch`, the `[phrases.arch]` section and new lines in `[phrases.help]`** (the start-up check lists them). New cloud tests; PC tests E1 to E10 added | Brief section 2.1 | #26 |
| 2026-12-23 | Tartarus gave the go-ahead for the whole 1.3 round in one go, with one round of PC tests at the end, so builders do not wait between steps | His choice, over stopping after each feature | #26 |
| 2026-12-23 | Tartarus answered the two open questions in the 1.3 brief, yes to both: Fauna refuses to start if the private reports channel and the public admin channel have the same ID, and `/arch` shows the first 25 names before anything is typed. The brief now says so and has no open questions. Nothing is built yet | A copy-paste slip must not make reports public, and people do not know the names in the archive | #25 |
| 2026-12-23 | The `/mat` image card is added to the 1.3 brief as step 3 (section 2.3); the final pass becomes step 4. Tartarus approved the design after five mockups: a green and cyan banner of diamond tiles, three numbers, and a price strip for each exchange. IC1 is gold with an ear of wheat when it is the exchange asked for; any other is cyan. The tiles are scattered at random for every card, which he chose over one fixed pattern per item. He also approved the new package it needs, Pillow. Nothing is built yet | Tartarus asked for the card to join this round | #24 |
| 2026-12-23 | New `docs/BUILD_BRIEF.md` for the 1.3 round: Archive (canned responses made by moderators) and private reports to moderators. It replaces the 1.2 brief, which stays in the Git history. Nothing is built yet | Tartarus asked for a brief of the two features that are ready in the feature plan. He may add the `/mat` image card before the build starts | #23 |

## 1.2

| Date | Change | Why | PR |
|---|---|---|---|
| 2026-12-22 | PC tests done: Tartarus ran the 1.2 checks in `docs/MANUAL_TESTS.md` on his PC with the test bot in the test server and reported no problems. D10 (the live server's normal stop) can only be run once Fauna is hosted | The 1.2 round is finished | #22 |
| 2026-12-22 | Design doc updated (Tartarus approved) for 1.2: private `/mat` failure messages, every matching trigger fires, startup and shutdown messages (new section 3.9), and the `running` note | Keep the design doc describing Fauna as built | #21 |
| 2026-12-22 | Step 4, final pass: all 203 cloud tests pass on Python 3.12 and 3.13, and the start-up run stops at the placeholder token as expected. Ctrl+C, a server stop signal and a forced kill were also tried on the real program with a stand-in for Discord: each gave the right messages. The PC test list for 1.2 (D1 to D10) is complete in `docs/MANUAL_TESTS.md` | Brief section 2.4 | #21 |
| 2026-12-22 | Step 3: Fauna posts in the admin channel when she comes online (once per start) and when she is stopped normally. If her last stop was not normal, the online message says so. She knows from a new `running` note in `data/state.json`, set once she is online and cleared on a normal stop. Normal means Ctrl+C, or the stop signal a Linux server sends, which she now handles. A goodbye that cannot be sent holds up the stop for at most 5 seconds. New file `fauna/features/startstop.py` (also in the `CLAUDE.md` folder layout). **An existing `config.toml` needs the new `[phrases.startstop]` section** (the start-up check lists what is missing). New cloud tests; PC tests D6 to D10 added | Brief section 2.3: moderators can see when she goes down or comes back, and whether it was planned | #21 |
| 2026-12-22 | Step 2: every word trigger that matches a message now fires, not just the first in the list. Each picks one of its own responses; all the reactions picked are added (the same emoji once, at most 20), but at most one text reply is posted, from the trigger highest in the list. The reply cooldown per channel is unchanged and never blocks reactions. If one reaction fails, the others still go ahead. The triggers guide, the template's comments and PC test B26 now describe the new rule. New cloud tests; PC tests D4 and D5 added | Brief section 2.2: with one trigger per message, a second trigger word was silently ignored | #21 |
| 2026-12-22 | Step 1: the three `/mat` failure messages (unknown ticker, no entry on that market, no price data yet) are now only seen by the person who typed the command. Price cards stay public, including "No trades in 7d". The wording is unchanged. New cloud tests; PC tests D1 to D3 added | Brief section 2.1: a typo should not clutter the channel for everyone | #21 |
| 2026-12-22 | New build brief for 1.2 (replaces the 1.1 brief, which stays in the Git history at commit `cf1cb71`): private `/mat` error messages, several triggers per message, and startup and shutdown messages. Tartarus gave the go-ahead for the whole round, so builders do not wait between steps | Each build round gets a new brief, written from the Fauna Feature Plan (sections 9, 10 and 12) | #21 |

## After 1.1

| Date | Change | Why | PR |
|---|---|---|---|
| 2026-12-21 | Fauna is now set up and started with the tool `uv`. `pyproject.toml` (what she needs) and `uv.lock` (the exact version of every package) replace `requirements.txt`. New commands: `uv sync` to set up, `uv run python -m fauna` to start her, `uv run python -m pytest` for the tests; nothing needs activating any more. Every document that explains setup or starting now says this: `FIRST_RUN.md`, `MANUAL_TESTS.md`, `TRIGGERS_GUIDE.md`, `BUILD_BRIEF.md`, `DESIGN_DOC.md` and `CLAUDE.md`. Package versions and Fauna's behavior are unchanged. **Each PC that runs Fauna needs uv installed once** (`FIRST_RUN.md` step 1) | It was recommended to Tartarus, who approved it. `requirements.txt` fixed only 2 of the 16 packages; now all of them are the same on every computer, with fewer setup steps | #20 |

## 1.1

| Date | Change | Why | PR |
|---|---|---|---|
| 2026-12-21 | PC tests done: Tartarus ran every check in `docs/MANUAL_TESTS.md` (B1 to B30, C1 to C10 and C1b) on his PC with the test bot in the test server. No failures. His notes on things to change later go to the Fauna Feature Plan. `MANUAL_TESTS.md` is kept, with its boxes left empty, as the checklist to re-run for later versions and library upgrades. `FIRST_RUN.md` no longer names a fixed number of passing cloud tests (it said 140; there are 176 now) | The 1.1 round is finished. A fixed test count goes out of date every round | 19 |
| 2026-12-17 | Step 4, final pass: all 176 cloud tests pass on Python 3.12 and 3.13; the start-up run stops at the placeholder token as expected; a 1.0 settings file is refused with a plain list of the 11 new settings to add. The PC test list for 1.1 (C1 to C10, plus C1b) is complete in one place in `docs/MANUAL_TESTS.md`. 1.1 is ready for its PC tests, run together with B1 to B30 | Brief section 3.4 | |
| 2026-12-17 | Design doc updated (Tartarus approved) for step 3: `/faunastatus` open to everyone with its per-person cooldown and own file; `/faunahelp` lists; folder layout | Keep the design doc describing Fauna as built | |
| 2026-12-17 | Step 3: `/faunastatus` is open to everyone (was moderators only). Same report for all, still only seen by the person who asked. New per-person cooldown `[cooldowns] status` (20 seconds) with a "please wait" reply. Its wording moved from `[phrases.admin]` to a new `[phrases.status]` section (description no longer says "Moderators:"). It has no on/off switch. Moved into its own file, `fauna/features/status.py`; `/faunapull` and `/faunatoggle` stay moderator-only in `admin.py`. `/faunahelp` lists it with the public commands. **An existing `config.toml` must get the new settings** (the start-up check lists them). `CLAUDE.md` folder layout lists `status.py`; B14 notes the change. New cloud tests (176 pass). PC tests C7 to C10 added | Brief section 3.3 (Q4 to Q7): members can check whether Fauna's data is current | |
| 2026-12-17 | Design doc updated (Tartarus approved) to describe what steps 1 and 2 built: `/mat` ticker suggestions, `{user}` in trigger replies (who it may ping), and that both starting triggers are reactions only | Keep the design doc describing Fauna as built | |
| 2026-12-17 | Decided: builders now work on the `claude-branch` branch for the whole round, without a pull request and merge after each step. One pull request into `main` at the end of the round. Each step still waits for Tartarus's go-ahead | Tartarus's choice: fewer merges for him | |
| 2026-12-17 | Step 2: autocomplete on the `/mat` ticker box. As a member types, Fauna suggests up to 25 items from `data/materials.csv` as `TICKER - Readable name` (exact ticker first, then tickers starting with the text, then names starting with it, then names containing it; alphabetical within each group). Picking one fills in the ticker; typing a ticker by hand still works as before. No suggestions for an empty box or while `/mat` is switched off; no cooldown. New cloud tests (170 pass). PC tests C2 to C6 added | Brief section 3.2: easier to find a ticker without knowing it by heart | 17 |
| 2026-12-17 | Decided (brief Q2): no text replies for now. The `fauna` and `insitor` triggers keep only their emoji reactions; replies can be added later by following the triggers guide | Tartarus's choice | 16 |
| 2026-12-16 | Step 1: `{user}` in a word-trigger reply becomes a mention of the person who wrote the message. Such a reply may ping only that person (no @everyone, roles or other members); every other reply pings nobody. The template's trigger comment now points to `docs/TRIGGERS_GUIDE.md` and explains `{user}`. The guide was checked against the code (it matches). New cloud tests: every TOML example in the guide loads and passes the config check, plus the `{user}` and ping rules (154 tests pass). PC tests C1 and C1b added to `docs/MANUAL_TESTS.md` | Brief section 3.1 (Q1); lets replies greet people by name without risking mass pings | 16 |
| 2026-12-16 | Build brief checked against the Fauna Feature Plan: nothing new to add (the `/mat` image card waits, by Tartarus's choice). Two fixes: the plan's new name, and step 1 no longer asks to add the `{user}` section to the triggers guide, which already has it (it now says to check the guide matches the code) | Keep the brief accurate before step 1 starts | 15 |
| 2026-12-16 | Agents now read `docs/DESIGN_DOC.md` as part of "Read first" in `CLAUDE.md` (after the brief, before this change log). The old "do not open it unless you must, and ask Tartarus first" rule is gone; "ask before modifying it" stays. The brief's step 0 now just points to that list | The design doc is about 7,000 tokens, cheap to read; the rule dated from the idea of splitting it into topic files, which is not needed at this size. Asking each time cost Tartarus's attention | 14 |
| 2026-12-16 | `CLAUDE.md` audit (Tartarus approved all): the token rule, "ask when in doubt", "explain plainly" and the network note are each said once instead of two or three times; the end-of-step routine is one numbered list (the brief's §0.2 now points to it); "ask before pushing to `main`" removed (it contradicted "never push to `main`"); "build strictly in order" left to the brief; the folder layout no longer lists `status.py`, which is not built yet; the start-up run command is spelled out. `README.md` now tells any AI agent to read `CLAUDE.md` first | Repeated rules cost context in every session and can drift apart; Anthropic's guidance is to keep `CLAUDE.md` short, specific and free of contradictions. The README line helps agents other than Claude Code find `CLAUDE.md` | 13 |
| 2026-12-16 | Decided: plans and ideas live in a planning doc (a Claude Doc outside the repo, easy to work on together). Each build brief is written from it. `docs/IDEAS.md` is dropped: builders tell Tartarus ideas in their reply instead | Tartarus's choice | 12 |
| 2026-12-16 | At the end of each build step, builders offer to update the design doc to describe what was built, and edit it only on Tartarus's yes | Keeps the design doc current without describing unbuilt features | 12 |
| 2026-12-16 | Design doc is now a living description of Fauna as she is: no version numbers, dates, test counts or "last updated" line. It describes only what is built; planned features live in the planning doc and the build brief. Its revision history is removed | Tartarus wants history and age kept only in this change log | |
| 2026-12-16 | History and decisions live only in this change log; the design doc and `CLAUDE.md` point agents here for more context | Tartarus's choice | |
| 2026-12-16 | Decided: Fauna is given the permissions she needs, not a specific role. Tartarus picks the roles by hand in each server (replaces the 2026-12-12 decision about the moderator plus custom moderator roles) | He will work out the roles himself at deployment | |
| 2026-12-16 | Triggers guide: replies with `{user}` ping the person who wrote the message; nothing else in a reply can ping | Matches the design doc and brief (the `{user}` code itself is built in 1.1 step 1) | |
| 2026-12-12 | Design doc now shows the 1.1 `/mat` ticker autocomplete from the brief | Tartarus wants the design doc to match the brief | 11 |
| 2026-12-12 | Document audit, Tartarus's decisions: `CLAUDE.md` now says the most recent build brief wins over the design doc (ask if unsure), and no other document says who wins | One clear rule in one place | |
| 2026-12-12 | Design doc: "ask Tartarus before modifying this file", and changes and decisions go in this change log instead; it now names this change log as the change record next to Git history | The doc gave two different rules for when it gets updated, and said Git history was the only change record | |
| 2026-12-12 | Design doc now shows the 1.1 decisions: `/faunastatus` for everyone (cooldown, no switch, own module `status.py`), `{user}` replies that ping only the author, and `status.py` in the folder layout (also in `CLAUDE.md`) | Tartarus wants the design doc to match the brief | |
| 2026-12-12 | Decided: `/faunastatus` wording moves to its own `[phrases.status]` section (brief Q7) | It no longer belongs with the moderator commands | |
| 2026-12-12 | Design doc: some features have on/off switches, not "every feature except alerts" | The moderator commands and `/faunastatus` have none | |
| 2026-12-12 | Decided: "store almost nothing" is gone. Fauna may store what her features need, but never the bot token or other sensitive information (ask Tartarus if unsure) | Tartarus's choice; the old list was stricter than what Fauna already stores | |
| 2026-12-12 | Token: agents copy the template and keep the placeholder; Tartarus pastes the real token into his own `config.toml`. `CLAUDE.md` no longer says to ask him how to supply it | Agents never see or handle the token | |
| 2026-12-12 | The design doc now says the cloud sandbox "may not be able to" reach Discord and refined-prices, like `CLAUDE.md` | Just in case it can | |
| 2026-12-12 | `CLAUDE.md` no longer points to the brief's "Questions to settle"; the brief no longer says "do not ask Tartarus to run the PC tests yet" | Tartarus's choice | |
| 2026-12-12 | Design rules moved out of `CLAUDE.md` (price source, storage, ignoring bots, one copy per token, Python and slash commands, one module per feature, settings in config, error log). They are in the design doc, and the brief's section 2 lists the ones builders need | `CLAUDE.md` is for how to work; design rules belong in the design doc and brief | |
| 2026-12-12 | The design doc no longer says nothing in 1.1 is built yet | The triggers guide already exists | |
| 2026-12-12 | The build brief's "Never do these" list no longer restates `CLAUDE.md`'s rules; it keeps only "Never DM anyone", which `CLAUDE.md` does not have | Repeating `CLAUDE.md` is pointless. Tartarus prefers design rules in the brief and design document, with `CLAUDE.md` focused on how to work | 10 |
| 2026-12-12 | Decided for 1.1: `/faunastatus` moves into its own module, `fauna/features/status.py` (the brief now says so instead of "propose it") | It is no longer a moderator command, so it no longer belongs in `admin.py` | |
| 2026-12-12 | The build brief no longer restates the rules in `CLAUDE.md`; it just says to read `CLAUDE.md` | Repeating them is pointless and let the two drift apart (the brief listed "no DMs" as a `CLAUDE.md` rule, but `CLAUDE.md` does not have it) | |
| 2026-12-12 | Pushing: changes reach `main` only through a pull request. On any other branch, builders may commit, push and open a pull request without asking. `CLAUDE.md` and the brief no longer say to ask before pushing | Tartarus's choice; he reviews and merges | |
| 2026-12-12 | Builders who add an idea to `docs/IDEAS.md` must tell Tartarus directly | He may not notice a new idea otherwise | 9 |
| 2026-12-12 | Added this change log. Builders read `CLAUDE.md`, the build brief and this file before starting, and record every change here. The manual tests are opened only when adding PC tests. Nothing tells builders to open the design document; they ask Tartarus first if they must | Keep the change history in one short file that every builder reads, instead of in the long design document | 9 |
| 2026-12-12 | `CLAUDE.md` and the build brief no longer tell builders to read the design document first | Tartarus wants builders to read only what they need | 9 |
| 2026-12-12 | Decided for 1.1: trigger replies can contain `{user}`, which mentions (and pings only) the person who wrote the message | Tartarus wants replies that name the person | 8 |
| 2026-12-12 | Decided for 1.1: Tartarus chooses reaction or reply per trigger by which list he fills in; any choice after that has an equal chance. No code change | Already how triggers work | 8 |
| 2026-12-12 | Decided for 1.1: `/mat` ticker suggestions start at the first letter typed (nothing for an empty box) | Tartarus's choice | 8 |
| 2026-12-12 | Decided for 1.1: `/faunastatus` for everyone, the same report as moderators get, a 20-second per-person cooldown, and no on/off switch | Tartarus's choice | 8 |
| 2026-12-12 | New build brief for 1.1 (replaces the 1.0 brief, which stays in the Git history at commit `acdcb89`) and a how-to guide for adding word triggers by hand (`docs/TRIGGERS_GUIDE.md`) | Each build round gets a new brief; Tartarus wants to add triggers himself | 8 |
| 2026-12-07 | Decided: 1.1 work does not wait for the 1.0 PC test. Tests come in two classes: cloud tests Claude runs while building, and PC tests grouped into one list that Tartarus runs at the end | More work gets done while Tartarus is away from the PC | |

## 1.0

### Build history

| Date | Change | PR |
|---|---|---|
| 2026-12-12 | Design document rewritten as a reference for 1.0, with Tartarus's answers on roles, welcome text and backups | |
| 2026-12-06 | First-run guide for the PC test (`docs/FIRST_RUN.md`) | 7 |
| 2026-12-06 | Step 7: word triggers (reactions and replies, per-channel text cooldown) | 7 |
| 2026-12-06 | Step 6: `/faunasay`, `/faunacredits` and `/faunahelp` | 6 |
| 2026-12-06 | Step 5: health alerts in the admin channel | 5 |
| 2026-12-06 | Step 4: moderator commands (`/faunastatus`, `/faunapull`, `/faunatoggle`) and feature switches | 4 |
| 2026-12-06 | Step 3: welcome post for new members | 4 |
| 2026-12-06 | Step 2: `/mat` price lookup and the Discord connection | 3 |
| 2026-12-06 | Step 1: settings loading, price download, status flag and item names | 2 |
| 2026-12-06 | Step 0: project setup | 1 |
| 2026-12-02 | Design document, build brief, manual tests, `CLAUDE.md` and `data/materials.csv` added | |

### Decisions

Copied from the design document's decision log on 2026-12-12. New decisions go in the sections above.

| Date | Decision | Why | Instead of |
|---|---|---|---|
| 2026-12-12 | This document rewritten from a Q&A template into a reference matching the built 1.0 | The template no longer matched what was built | Patching the old template |
| 2026-12-12 | No backups beyond GitHub; no success criteria needed | Nothing stored is precious; a small community bot | Scheduled backups; measured goals |
| 2026-12-12 | In ICON, Fauna gets the normal moderator role plus a custom moderator role | Many permissions, but nothing dangerous or that cannot be cleaned up | A minimal custom role only |
| 2026-12-06 | The price download runs inside the bot, not as a separate job | One program to start and keep running | A separate updater process |
| 2026-12-06 | "Insitor" gets a reaction with the ICLOGO emoji, not a posted emoji | Tartarus's choice; text replies come later | Posting the emoji as a reply |
| 2026-12-06 | Triggers ignore capitals and match inside longer words | Triggers are for fun; misfires are fine | Whole words only |
| 2026-12-06 | Messages others can see are in Fauna's first person, but sparingly | Fits a classic, mechanical AI | Neutral wording; frequent self-reference |
| 2026-12-06 | The stale warning and notice are worked out from the data's age, not the status flag | During a long outage the flag says "failed", which would have hidden the warning | Using the flag only |
| 2026-12-06 | /faunapull still works while the scheduled pull is switched off | Moderators can always pull by hand | Blocked while off |
| 2026-12-06 | Moderator commands named /faunastatus, /faunapull, /faunatoggle | Chosen by Tartarus from Claude's proposal | |
| 2026-12-06 | The /mat market is a dropdown of the six exchange codes | No typos; shows the choices | Typed market code |
| 2026-12-06 | The target row on /mat is labeled just "10%" | Shorter | "Target production (10%)" |
| 2026-12-06 | /mat footer time is the embed's own timestamp, shown in each reader's local time | Discord can't convert times inside footer text, but converts the embed timestamp | A fixed UTC time in the footer text |
| 2026-12-02 | A build brief (`docs/BUILD_BRIEF.md`) and `CLAUDE.md` guide the build; the brief wins over this file | One precise specification for the agent | Building straight from this file |
| 2026-12-02 | Item names in materials.csv with exactly four columns (ticker, fio_name, readable_name, category); names and categories from ManhimOne's hand-checked list; credits outside the CSV | More accurate than our own review; the file may be shared with the community | Our own table; extra columns |
| 2026-12-02 | Error log kept forever in its own file | Errors only, so it stays small | Rotating log |
| 2026-12-02 | Assume permission from razenpok to use refined-prices; credit razenpok | Low load and credit given | Asking first |
| 2026-12-02 | Friend's server, with a shell login for deploying; OS still unknown | Enough access to deploy | Hosting elsewhere |
| 2026-12-02 | Word triggers moved into 1.0; only the first matching trigger fires; per-channel text cooldown | Simple enough for the first version | Parked for later |
| 2026-12-02 | Develop in Claude Code in the cloud with a separate test server and test bot; private GitHub repo; deploy later to a friend's server | Keeps ICON untouched while testing; GitHub allows rollback | Testing in a channel in ICON |
| 2026-12-02 | Settings, phrases and credits text live in one config file in labeled sections; token entered by hand | Easy to find and edit; token never in the code or on GitHub | Settings inside the code |
| 2026-12-02 | Python, agent-written with explanatory comments, built with Claude Code | Tartarus wants to learn from the code | JavaScript (discord.js) |
| 2026-12-02 | Moderators get the admin commands and a switch for every feature; /faunasay is owner only | Tartarus trusts the moderators | Admin-only for everything |
| 2026-12-02 | No member data kept; rejoiners get a new welcome; other bots ignored | Simplicity | A list of welcomed users |
| 2026-12-02 | No DMs: only a welcome post with an @mention in the welcome channel | Same message without Discord's rule on contacting users | Intro DM; opt-in DM button |
| 2026-12-02 | 20-second per-person cooldown on /mat, with an ephemeral "too soon" reply | Limits spam without cluttering the channel | Global cooldown; self-deleting message |
| 2026-12-02 | /mat reply is a public embed that credits refined-prices in the footer | Visible to everyone; an embed leaves room for images later | Plain message |
| 2026-12-02 | Data is stale after 2 days: a warning on /mat plus a one-time admin notice; every failed pull alerts admins | 7-day averages don't need precision; refined-prices gaps of about 24 hours would trip a tighter limit | Stale at 24 hours |
| 2026-12-02 | Prices come only from refined-prices, pulled to our own copy every 6 hours; no FIO calls | razenpok already pulls FIO regularly for everyone; no database lookup per command | Querying FIO directly |
| 2026-12-02 | Named Fauna: a sci-fi AI persona, but a plain bot with no AI | Fits the theme; gentle but mechanical voice | A real AI assistant |
| 2026-12-02 | Private bot for the ICON Discord only | Tartarus controls the server; no public-bot verification or privacy policy needed | Public bot anyone can invite |
