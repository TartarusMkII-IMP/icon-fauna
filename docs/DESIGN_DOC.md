# Discord Bot "Fauna" Design Doc

A pre-planning checklist. Fill in the blanks, check things off, and mark anything you're unsure about as an open question in Section 15. Skip what doesn't apply, but skip it on purpose.

**Bot name:** Fauna  **Owner: **ICON  **Status:** Draft  **Last updated:** 2026-12-02

## 1. Purpose and Scope

- [ ] One-sentence pitch: This bot helps ICON Discord members check Prosperous Universe (PrUn) prices and plan bases with the production math, and it greets new users.
- [ ] The problem it solves: price checks and base-planning math (e.g. how much of an item to produce and still stay profitable).
- [ ] Success criteria (how will you know it's working? e.g. fewer mod pings, more event signups)
- [ ] Non-goals: not actually AI (no LLM or free-form language understanding); it only presents an assistant-style persona and handles basic interaction.
- [ ] Private: built only for the ICON Discord, which you control. Not a public bot, so no invite-for-anyone, verification, or public privacy policy needs for now.
- [ ] Is it a hobby project, a community tool, or something you might maintain long term?

## 2. Users and Audience

- [ ] Who uses it: everyone in the ICON Discord, including new members arriving for the first time
- [ ] Expected scale: one server (ICON); scale is not known yet and does not need to be settled for v1
- [ ] Who can see or trigger what: /mat, /faunacredits and /faunahelp are open to everyone (/faunahelp shows moderators an extra list); moderator-only commands are listed in Section 9, and /faunasay is for you only
- [ ] Languages or accessibility needs
- [ ] Age and sensitivity of the audience (affects safety and data choices)

## 3. Features and Commands

List each feature as its own item, then fill in the sub-checklist.

- [ ] Core features (v1): a welcome post in #welcome-mat that @mentions the new member, a /mat price and volume lookup (no DMs), and word triggers
- [ ] FaunaSay command (owner only): you run it with a plain-text message and Fauna posts it as herself, as though you speak through her. Only your user ID (87596565149028352) can use it, checked on every use. Typed as /faunasay \[channel\] \[text\] (Discord requires lowercase command names). It posts the text in the chosen channel. Mentions work as typed, including @everyone, as long as Fauna has the Mention Everyone permission; there are no extra checks and no handling for a failed post, since you will see it and check her permissions yourself. The channel is chosen with Discord's channel picker, not typed as an ID.
- [ ] FaunaCredits command: anyone can run it (typed as /faunacredits). Fauna prints a credits message thanking the people who have helped. The text is pre-written in the config file, in its own clearly labeled spot so it is easy to find; a placeholder for now

  FaunaHelp command: anyone can run it (typed as /faunahelp). Fauna checks the roles of the person who ran it and replies with ephemeral messages (only they see them), each command with a one-line description and an example (for example /mat rat nc1). Everyone gets a first message listing the public commands. Members with the @moderator role get a second, separate ephemeral message listing the usual public commands plus the moderator-only ones; the second message does not replace the first. Ordinary members get only the first. /faunasay is listed only for you (the owner)
- [ ] Word triggers: Fauna reads messages and, when one contains a trigger word or phrase from a list in the config file, responds with an emoji reaction or a posted message (including server emojis), chosen at random from the responses listed for that trigger. Each message fires only the first matching trigger in the list. Examples: "Fauna" gets an eyes emoji reaction; "Insitor" gets the matching server emoji posted. Fauna ignores bots, including herself. Text responses have a cooldown per channel, set by a variable in the config file (starting at 15 seconds); emoji reactions have none, if possible. Adding a trigger means adding an entry to the list in the config file
- [ ] Nice-to-have features (v2+): fuller base-planning math (v1 /mat only shows the 10% production target); other future capabilities not yet defined
- [ ] /mat output: full item name (e.g. basic rations), 7-day VWAP on the chosen market (IC1 in the example), 7-day volume, and 7-day volume divided by 7 as an estimate of daily volume (fields VWAP7D, Traded7D, AverageTraded7D), then the embed footer: "Data updated @ \[time\] via refined-prices". It also shows 10% of the estimated daily volume as the target production. Items with no trades in 7 days (empty or zero values) show "No trades in 7d" instead. If the data is stale (over 2 days old), the reply adds a warning saying so. Failure behavior: Fauna prints a message explaining that it can't do something
- [ ] Interaction types to use: slash commands for v1 (e.g. /mat rat); others (autocomplete, buttons): \_\_\_\_
- [ ] Passive behavior: on member join, post a welcome in #welcome-mat (ID 1523593036578295870) that @mentions the new member, and send no DM. The welcome points to the rules (#rules, ID 1523592383667900446) and gives a general mention of the nickname format "\[CLAN\] User Name | company code" (example: "\[ICON\] TartarusMkII | IMP"), with no enforcement. Bots that join are ignored
- [ ] Command naming: /mat, the same name as the in-game command, taking a material ticker and an optional market code; if no market is given it defaults to IC1 (e.g. /mat rat, or /mat rat nc1)
- [ ] Cooldowns: /mat has a 20-second cooldown per person. If someone runs it too soon, Fauna replies with an ephemeral message (only they see it), so nothing needs to be deleted
- [ ] Scheduled or recurring jobs (reminders, announcements, cleanups)
- [ ] Integrations: price data from refined-prices (our own periodically downloaded copy of all.json, not FIO), using the 7-day volume weighted average. Default market IC1, with the option to choose another market. all.json has a section per exchange code (IC1 Hortus, NC1 Moria, CI1 Benten, AI1 Antares I). Verified in the file: each entry has VWAP7D, Traded7D and AverageTraded7D (empty when an item had no trades in 7 days). The file also covers CI2 (Arclight) and NC2 (Hubur). Gap: it has tickers only, no full item names, so names come from data/materials.csv with four columns: ticker, fio\_name, readable\_name, category (see the decision log). Limits, costs, keys: no key or cost. The file is about 1.4 MB, pulled 4 times a day (roughly 170 MB a month), tiny next to GitHub's soft 100 GB a month limit for Pages sites

**Welcome post (#welcome-mat), where {User} becomes an @mention of the new member:**

> Hello {User}, welcome to the Insitor Cooperative Operations Network! Our rules are here: (link to rules channel). Please remember to update your name to the correct format: (CORP) (Usr Name) | (Company). So for example, \[ICON\] TartarusMkII | IMP. You can change your nickname by typing /nick in any channel. Thanks!

Rules channel: #rules (ID 1523592383667900446).

**Feature table (copy one row per feature):**

| Feature | Trigger | Who can use it | Inputs | Output | Priority |
| --- | --- | --- | --- | --- | --- |
|  |  |  |  |  | v1 / v2 |

## 4. Permissions, Intents, and Access

- [ ] Minimum bot permissions: View Channel and Send Messages in #welcome-mat (ID 1523593036578295870) and in #admin-discussion-public (ID 1523600334793216070; only moderators can post there, so Fauna will be given the moderator role or a custom role; a reminder of this is kept in the config file), and no Administrator. Anything else: Embed Links (for the /mat embeds), Mention Everyone (so @everyone in /faunasay messages works; you check her permissions yourself); for word triggers: Read Message History, Add Reactions, and Send Messages wherever they work
- [ ] OAuth2 scopes: `bot` and `applications.commands` at minimum
- [ ] Gateway intents: Server Members (privileged), needed to detect new members joining for the welcome post. It is enabled in the developer portal, and approval is only required at 100+ servers
- [ ] Message Content intent (privileged): needed in v1 so Fauna can read messages for word triggers. Switch it on in the developer portal; approval is only required at 100+ servers. She reads the text but stores none of it
- [ ] Role hierarchy: not a concern for v1, since Fauna doesn't manage roles or change nicknames
- [ ] Per-command permissions: /mat works in every channel where users can post, for everyone; admin and testing commands are moderator-only (role @moderator, ID 1524648130656731268); the FaunaSay command is for you only (user ID 87596565149028352)
- [ ] DMs vs. servers: Fauna sends no DMs and only posts in server channels
- [ ] Invite link generated with the exact permission set

## 5. Data and Storage

- [ ] What data is stored: the price copy of all.json, an error log, the data status flag, and each feature's on/off state. Fauna remembers only the name of the user who triggered a welcome or a command, and discards it after the response
- [ ] What data is NOT stored on purpose: any other per-user data, message content, and command history
- [ ] Storage choice: our own local copy of the refined-prices all.json, refreshed every 6 hours by a job running alongside the bot; Fauna reads that copy for /mat, so no FIO calls
- [ ] Data model: the all.json entries, keyed by FullTicker (e.g. RAT.IC1)
- [ ] Per-server vs. global configuration: one server only; channel IDs (#welcome-mat, #rules, #admin-discussion-public) are kept in config
- [ ] Retention: user names are discarded after each response; error log retention: \_\_\_\_
- [ ] User data deletion or export: nothing per-user is kept, so none needed
- [ ] Backups and restore testing
- [ ] Migration plan for schema changes

## 6. Architecture and Tech Stack

- [ ] Language and library: Python; library to confirm (discord.py is the usual choice)
- [ ] Project structure: all settings (channel and role IDs, cooldowns, pull interval, stale threshold, default market) live in one separate config file that is easy to find. Fauna's phrases and message texts each live in their own clearly labeled section. All of it can be edited quickly by hand. Each feature is its own module, so new ones can be added later without reworking the rest
- [ ] Processes: the Fauna bot plus a separate updater job that refreshes the price copy every 6 hours. One server, so no sharding
- [ ] Config management: the bot token is a placeholder that you, as administrator, enter manually on deployment; it never goes in the code or in a chat. The test bot and the live Fauna each have their own token. Channel and role IDs live in the config file
- [ ] Dependency list and version pinning
- [ ] Error handling strategy: global handler, user-facing error messages, logged details
- [ ] Async and concurrency concerns (blocking calls, long-running tasks, timeouts)
- [ ] Handling Discord's rate limits and the 3-second interaction response window (defer for slow commands)
- [ ] Version control: GitHub (account TartarusMkII-IMP), in a private repository, with a walkthrough planned since it's new to you
- [ ] Building with AI agents: the code is agent-written, with comments on each section explaining its purpose and how it works, so you can read it and learn from it. How it is reviewed and tested before deploying: \_\_\_\_

## 7. User Experience and Interaction Design

- [ ] Tone and personality: Fauna, themed as a sci-fi AI or virtual intelligence, though it is only a bot and not an actual agent. Her voice is gentle but still mechanical, like a classic sci-fi AI. Appearance: her profile picture is meant to look like a virtual anthropomorphic doe with a glowing green overlay, to be provided by hand later; the species may change
- [ ] Response style: /mat replies are public, visible to everyone. Replies are embeds, since Fauna may later produce an embedded image; the "Data updated" line goes in the embed footer
- [ ] Embed style: colors, icons, footer conventions
- [ ] Help command or onboarding flow for new users
- [ ] Confirmation steps for destructive actions
- [ ] Error messages: unknown ticker: "Unknown ticker. Please try again." Failed lookup: "Failed lookup", followed by which piece of data is missing
- [ ] Pagination or long-output handling (message length limit is 2,000 characters; embeds have their own limits)
- [ ] Accessibility: readable without color, emoji-only meaning avoided, alt text where relevant
- [ ] Mobile layout check (many members use phones)

## 8. Moderation, Safety, and Abuse Prevention

- [ ] Abuse: /mat spam is limited by the 20-second cooldown per person. The welcome post happens once per join, so no cap is needed, and Carl-bot protects the server otherwise. A member who leaves and rejoins gets a new welcome, for simplicity: Fauna keeps no list of welcomed users. She ignores other bots joining
- [ ] Input validation: unknown tickers get "Unknown ticker. Please try again."
- [ ] Allowed mentions settings so the bot can't be tricked into mass pings
- [ ] Audit logging for moderator-facing actions
- [ ] Blacklist or block list for abusive users or servers
- [ ] Escalation path: who handles reports about the bot
- [ ] Handling of sensitive content (NSFW channels, age-gated spaces)
- [ ] Any automated enforcement: false positive handling and appeal path

## 9. Configuration and Administration

- [ ] Settings moderators can change: per-feature on/off toggles, by command. Everything else (IDs, phrases) is edited by hand
- [ ] How they change them: setup command, config command group, web dashboard (later)
- [ ] Sensible defaults so the bot works with minimal setup
- [ ] Per-feature on/off: every feature has a moderator-only command to toggle it
- [ ] Admin-only commands: moderators only (role @moderator, ID 1524648130656731268). They include checking the age of the refined-prices data and any commands made for testing functions. A command to make the system pull new price data from refined-prices right now, also moderator-only, with a 20-second cooldown
- [ ] Changelog: kept for our own purposes and packaged with the system; Fauna does not present it

## 10. Hosting and Deployment

- [ ] Where it runs: built and tested in Claude Code in the cloud (a Linux sandbox that starts from the GitHub repo) during development, then on server space offered by a friend once it's ready
- [ ] Budget: server space is offered by a friend
- [ ] Process management and auto-restart: depends on the friend's server; to come back to: \_\_\_\_
- [ ] Environments: Fauna and her system are built and tested in Claude Code in the cloud at first (the sandbox only runs her while a session is open, and it may not be able to reach Discord or the price source; if it cannot, we pick another place to test, such as a PC). Test location: a separate test server with a separate test bot (its own token); the channel IDs are swapped in the config file
- [ ] Deployment steps: to write once we know the friend's server (a remote login is likely). To come back to: its operating system, how you log in, how the bot restarts, \_\_\_\_
- [ ] Slash command registration strategy (guild-scoped while testing, global when ready; global updates can take time to propagate)
- [ ] Rollback: code kept in GitHub (new to you, so a walkthrough is planned), so a broken update can be reverted
- [ ] Uptime: meant to be up 24/7 on the friend's server, where you can use your instance freely

## 11. Security

- [ ] Bot token: a placeholder that you fill in manually on deployment, kept out of GitHub
- [ ] Token rotation procedure if it leaks
- [ ] `.gitignore` covers env files and local databases
- [ ] Principle of least privilege for hosting accounts, database users, and API keys
- [ ] Third-party API keys: none needed so far, since refined-prices is a public file
- [ ] Dependency updates and vulnerability checks
- [ ] Logs never contain the token or member information
- [ ] Access: only you, for the developer portal, the GitHub repository, and the server Fauna runs from. Other moderators only run the moderator commands in Discord

## 12. Compliance and Policy

- [ ] Read and follow Discord's Developer Terms of Service and Developer Policy. Decided: Fauna sends no DMs, so the policy's rule against contacting users without their explicit permission (July 8, 2024 version) isn't a concern
- [ ] Privacy policy and terms of service (needed for public bots and for verification)
- [ ] Message content and user data usage disclosed honestly
- [ ] Rules for storing or processing message content, especially anything involving AI or third-party services
- [ ] Handling of minors' data and regional privacy laws (GDPR, CCPA) if public
- [ ] Bot verification requirements at 75+ servers, and privileged intent approval at 100+
- [ ] Licensing: refined-prices has no license of its own; the refined-prun extension repo is MIT-licensed, and the extension itself loads all.json from refined-prun.github.io/refined-prices (the URL we'd use). Open: ask razenpok to confirm bot use is fine

## 13. Testing and Quality

- [ ] Test server with the test bot (its own token), including a role standing in for @moderator so the moderator commands can be tried
- [ ] Manual test checklist per feature (happy path, edge cases, bad input)
- [ ] Permission tests: does it behave correctly when the bot lacks a permission?
- [ ] Automated tests: a small set covering the data logic only (reading all.json, empty values, the 10% math, the stale check), run with one command and kept a small share of the project
- [ ] Load or spam test for rate-limit behavior
- [ ] Failure tests: database down, API down, Discord outage, restart mid-task
- [ ] Welcome flow test: ask someone else to join the test server (no spare account of your own). After testing there, no further trial period in ICON is planned

**Full test checklist (run in the test server with the test bot):**

- [ ] Start the bot and the data pull; Fauna shows as online in the member list
- [ ] Have someone join: the welcome post appears in the welcome channel with an @mention and the rules link
- [ ] Add a bot to the server: Fauna ignores it
- [ ] /mat rat (no market given, so IC1 is used): the embed shows the full name, 7-day VWAP, 7-day volume, estimated daily volume, the 10% target, and the footer "Data updated @ \[time\] via refined-prices"
- [ ] /mat with another market code (e.g. /mat rat nc1) works
- [ ] /mat with a made-up ticker: "Unknown ticker. Please try again."
- [ ] /mat for an item with no trades in 7 days: "No trades in 7d"
- [ ] Run /mat twice within 20 seconds: the second gets an ephemeral cooldown reply
- [ ] As a moderator: the data-age check, forced data pull, and each feature toggle work; as a non-moderator they are refused
- [ ] Toggle the welcome off, have someone join (nothing is posted), then toggle it back on
- [ ] Simulate stale data (e.g. lower the stale threshold in the test config): /mat adds the stale warning and one admin notice is posted; restore it and one recovery notice is posted
- [ ] Simulate a failed pull (break the source address): an admin alert is posted; restore it
- [ ] Restart the bot: the toggles and the data status are remembered
- [ ] /faunasay: works for you, is refused for anyone else, and posts the text in the chosen channel as Fauna
- [ ] /faunacredits prints the credits text from the config file; change the text in the config file, restart, and check it updates

  /faunahelp: a regular member gets one ephemeral message listing the public commands; a moderator gets that plus a second, separate ephemeral message with the moderator commands (the second does not replace the first); /faunasay is listed only for the owner
- [ ] Word triggers: a message with a trigger word gets its reaction or response; a message with two triggers gets only the first in the list; bots are ignored; a second text response in the same channel within the cooldown is skipped while reactions still work; changing the cooldown value in the config file takes effect after a restart
- [ ] Check the error log has entries for the failures you caused, and no token or member information

## 14. Monitoring, Maintenance, and Support

- [ ] Logging: errors only, for now
- [ ] Error alerts: every 6 hours the system tries to download from refined-prices, then a check sets a status flag: healthy, stale (timestamps in the file over 2 days old), or download failed. If the feed fails, we wait for refined-prices to return. Fauna alerts admins after every failed pull, in case it signals a larger problem; a moderator can temporarily disable the data pull to stop the alerts. She also posts once when the data first goes stale, and once more when an update is current again, posting a notice in #admin-discussion-public (ID 1523600334793216070)
- [ ] Health checks: no outside monitoring. You check whether Fauna shows as online in the member list and responds; the server's process manager restarts her after a crash (to settle with your friend's server)
- [ ] Metrics: none for now, since no command history is kept
- [ ] Support: players tell you directly about problems and feature requests; Fauna handles none of it
- [ ] Maintenance: dependency versions are pinned. Revisit every few months or when something breaks, using Claude Code to upgrade one library at a time, run the tests, then run the full test checklist in Section 13
- [ ] Plan for handling API deprecations
- [ ] Plan if you stop maintaining it (shutdown notice, data cleanup)

## 15. Launch Plan and Roadmap

- [ ] v1 scope: welcome post, /mat, moderator commands and toggles, health alerts, /faunasay, /faunacredits, /faunahelp, and word triggers. Next step once this doc is finished: write a separate build brief for Claude Code (with Claude's help)
- [ ] Build order: 1) config and data pull, 2) /mat, 3) welcome post, 4) moderator commands and toggles, 5) health alerts, 6) /faunasay, /faunacredits and /faunahelp, 7) word triggers. Target dates: none set
- [ ] Launch: test in the separate test server, then go live in ICON; no expansion planned
- [ ] Announcement plan and documentation (command list, FAQ, setup guide)
- [ ] Feedback: players tell you directly
- [ ] Parked ideas (v2+): none for now; word triggers moved into v1

**Not in the first version:**

- Autocomplete, buttons and other interaction types (slash commands only for now; revisit when we experiment with more embed elements)

## 16. Open Questions and Decision Log

**Open questions:**

1. How you will review the agent-written code before deploying (Section 6): decided. Claude Code explains each build step in plain language and runs the automated tests; you then check the behavior yourself with the Section 13 test checklist, running a test version of the bot on your own PC against the test server, instead of reading the code line by line
2. Walkthroughs still to do: the Discord developer portal and bot token, and the GitHub account and private repository
3. Done: a separate build brief for Claude Code (docs/BUILD\_BRIEF.md) and a CLAUDE.md for the repository are written; remaining is putting them in the repo and starting the build

**Decisions made (record what, why, and when):**

| Date | Decision | Reasoning | Alternatives considered |
| --- | --- | --- | --- |
| 2026-12-02 | Private bot for the ICON Discord only | You control the server; no public-bot verification or privacy policy needed | Public bot anyone can invite |
| 2026-12-02 | Named Fauna: a sci-fi AI persona, but a plain bot with no AI | Fits the theme; gentle but mechanical voice | A real AI assistant (listed as a non-goal) |
| 2026-12-02 | Prices come only from refined-prices, pulled to our own copy every 6 hours; no FIO calls | razenpok already pulls FIO every 12 hours for everyone; no database lookup per command | Querying FIO directly |
| 2026-12-02 | Data is stale after 2 days: a warning on /mat plus a one-time admin notice; every failed pull alerts admins | 7-day averages don't need precision; refined-prices gaps of about 24 hours would trip a tighter limit | Cold at 24 hours with a 12-hour outdated note |
| 2026-12-02 | /mat reply is a public embed with the footer "Data updated @ \[time\] via refined-prices" | Visible to everyone; an embed leaves room for images later; credits the source | Plain message |
| 2026-12-02 | 20-second per-person cooldown on /mat, with an ephemeral "too soon" reply | Limits spam without cluttering the channel | Global cooldown; self-deleting message |
| 2026-12-02 | No DMs: only a welcome post with an @mention in #welcome-mat | The post carries the same message; avoids Discord's rule on contacting users without permission | Intro DM; opt-in DM button |
| 2026-12-02 | No member data kept; rejoiners get a new welcome; other bots ignored | Simplicity | A list of welcomed users |
| 2026-12-02 | Moderators get the admin commands and a toggle for every feature; /faunasay is for you only | You trust the moderators; /faunasay needs no extra checks | Admin-only for everything |
| 2026-12-02 | Python, agent-written with explanatory comments, built with Claude Code | You want to learn from the code | JavaScript (discord.js) |
| 2026-12-02 | Settings and the credits text live in one config file, Fauna's phrases in their own labeled section; token entered manually on deployment | Easy to find and edit; token never in the code or on GitHub | Settings inside the code |
| 2026-12-02 | Develop in Claude Code in the cloud (so work can continue away from the PC) with a separate test server and test bot; private GitHub repo; deploy later to a friend's server | Keeps ICON untouched while testing; GitHub allows rollback | Testing in a channel in ICON |
| 2026-12-02 | Word triggers (a list in the config, which is also the easy way to add simple custom responses) moved up into v1; each message fires only the first matching trigger; text responses have a per-channel cooldown set in the config file | Simple enough for the first version; built as a list of triggers and responses in the config | Parked for v2 |
| 2026-12-02 | Friend's server: friend sets up a shell and a login for deploying and editing; OS still unknown | Enough access to deploy; revisit only if an obvious problem appears | Hosting elsewhere |
| 2026-12-02 | Assume permission from razenpok to pull refined-prices; credit razenpok | Low load (4 pulls a day) and credit given in the credits text | Asking first |
| 2026-12-02 | Error log kept forever in its own file | Errors only, so it should stay small | Rotating or time-limited log |
| 2026-12-02 | Section 1 trimmed to a summary; expected scale left unanswered; slash commands only for v1; roadmap table replaced with a list of what is not in v1 | The old blanks came from the early template; scale cannot be known yet | Filling in the blanks and the table |
| 2026-12-02 | Item names live in materials.csv with exactly four columns: ticker, fio\_name, readable\_name, category (UTF-8, header row kept). Fauna matches on ticker; fio\_name keeps FIO's original spelling, typos included; readable\_name is what players see. readable\_name and category come from ManhimOne's hand-checked materials.tsv; the loader reads columns by header name, and the file has no comment lines. A ticker missing from the file shows as the bare ticker | Tickers and fio\_name come from FIO's allmaterials list; names and categories come from ManhimOne's hand-checked file, which is more accurate than our own review. Credit for both lives in a separate credits note, not in the CSV; the file may be shared with the PrUn community | Our own table built by hand; extra columns kept in the bot's file |

## 17. Risks

| Risk | Likelihood | Impact | Mitigation |
| --- | --- | --- | --- |
| Token leak | Low | High: someone could act as Fauna | Token only in a manual placeholder, never on GitHub or in chats; private repo; reset the token in the developer portal if it leaks |
| Fauna's role is broader than she needs (moderator role) | Low | Medium | Use a custom role with only the permissions she needs; a reminder is kept in the config file |
| refined-prices stops updating, changes format, or goes away | Medium | High: /mat has no data | Stale warning and admin alerts; "Failed lookup" names the missing field; ask razenpok; falling back to FIO would need a redesign |
| Discord API or policy change | Low | Medium | Pinned versions; slash commands only; no DMs; upgrade one library at a time with the tests and the checklist |
| Abuse or spam of features | Low | Low | 20-second /mat cooldown; moderator toggles; trigger responses ignore bots and use a per-channel cooldown set in the config |
| Hosting outage | Medium | Medium | Friend's server with auto-restart (to settle); check her online status in the member list; only ever run one copy per token |
| A /faunasay mistake (such as an unwanted @everyone) | Low | Medium | Owner-only; accepted by choice with no extra checks, since deleting a message does not un-notify people |
| Maintainer time runs out | Medium | Low | Small commented code, pinned versions, GitHub history, and a changelog; if you stop, shut Fauna down and tell members |

Likelihood and impact are first-pass estimates for you to adjust.
