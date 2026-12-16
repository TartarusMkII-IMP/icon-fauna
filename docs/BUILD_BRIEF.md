# Fauna 1.1 build brief

This is the specification for building **Fauna 1.1** with Claude Code. Each build round gets a new
brief that replaces the previous one. The 1.0 brief is kept in the Git history (it is the version of
this file in commit `acdcb89`).

Sources: sections 2, 3 and 4 of the "Fauna 1.1 Feature Plan" (a Claude Doc), and Tartarus's answers
recorded in section 6 below. What has changed so far is in `docs/CHANGELOG.md`.

| | |
|---|---|
| Version being built | 1.1 |
| Starts from | `main` with all of 1.0 (140 cloud tests pass, 2026-12-12) |
| Brief written | 2026-12-12 |

## 0. How to work through this brief

1. Before writing any code, read the repo's `CLAUDE.md`, then this whole brief, then
   `docs/CHANGELOG.md`. Do not open `docs/DESIGN_DOC.md` unless you must, and ask Tartarus first.
2. Build the steps in section 5 **in order**. Do not start a step until the previous one is finished and
   Tartarus has said to continue.
3. Any question in section 6 marked **open** must be answered by Tartarus before the step that needs it.
   Do not guess.
4. Tartarus is new to coding. Explain every step in plain language.
5. Do not add features beyond this brief. Tell Tartarus about new ideas in your reply.

### 0.1 Two classes of tests

Work does not wait for Tartarus's PC. Every step has two kinds of checks:

| Class | Who runs it | When |
|---|---|---|
| **Cloud tests** (Part A) | Claude, alone, in the cloud sandbox: `python -m pytest` plus a start-up run | During the step. The step is not finished until they pass |
| **PC tests** (Part B) | Tartarus, on his PC, with the test bot in the test server | All together, at the end of the round, when Tartarus is back at the PC |

- Each step adds its PC tests to **one list**: the "Fauna 1.1" section at the end of
  `docs/MANUAL_TESTS.md`, numbered C1, C2, C3 and so on. Never scatter them.
- At the end of each step, say which C items it added.
- Testing everything at the end is harder than testing step by step, so make each C item say exactly
  what to do and what he should see.

### 0.2 End of each step

Run the cloud tests, summarize in a few plain sentences what was built and what the tests proved,
add the step's entries to `docs/CHANGELOG.md` (what changed and why, in plain words), commit with a clear message, push to the working branch (changes reach `main` only through a pull
request, as `CLAUDE.md` says), and ask Tartarus whether to continue.

## 1. What 1.1 adds

| Step | Feature | Plan section | Code change? |
|---|---|---|---|
| 1 | Word triggers: a how-to guide, and `{user}` in replies | 2 | Yes, small |
| 2 | Autocomplete on the `/mat` ticker | 3 | Yes |
| 3 | `/faunastatus` for everyone | 4 | Yes |
| 4 | Final pass: all cloud tests, the PC test list, the docs | | No |

Everything in 1.0 keeps working exactly as before unless a step below says otherwise.

## 2. Unchanged rules

Read `CLAUDE.md`: all of its rules still apply. No new dependencies are needed for 1.1; ask before adding any.

Design rules that still apply (from the design document, so you do not need to open it):

- Price data comes only from refined-prices (`https://refined-prun.github.io/refined-prices/all.json`),
  downloaded to a local copy. Fauna never calls FIO.
- Fauna may store what her features need, but never the bot token or other sensitive information (such
  as personal details about members). Ask Tartarus if unsure what counts. 1.1 needs nothing new stored.
- Ignore other bots, and Fauna herself, everywhere.
- Only one copy of the bot runs per token; a second copy answers every command twice.
- Python 3.12 or newer, `discord.py` 2.x, `asyncio`. Slash commands only (`app_commands`); command
  names are lowercase.
- Each feature is its own module under `fauna/features/`.
- Settings, IDs, cooldowns, thresholds, phrases and the credits text live in `config.toml`, in labeled
  sections, so Tartarus can edit them by hand. Never hard-code them.
- Log errors only, to `logs/errors.log`, kept forever (no rotation). Never log the token or member
  information.

## 3. The features

### 3.1 Word triggers: text replies and a how-to guide (step 1)

**Already built in 1.0** (confirmed in `fauna/features/triggers.py`, `fauna/config.py` and
`tests/test_triggers.py`): each `[[triggers]]` block in `config.toml` has a `messages` list next to
`reactions`. Fauna picks one response at random from both lists together. Text replies share a cooldown
per channel (`[cooldowns] trigger_text`, 15 seconds); reactions have none. The config check at start-up
refuses a trigger with no words, or with no reactions and no messages. Both starting triggers
(`fauna`, `insitor`) have empty `messages` lists.

**To build:**

1. `docs/TRIGGERS_GUIDE.md`: a plain-language how-to for Tartarus, written for someone who has never
   edited a settings file. **A first version was written with this brief (2026-12-12).** Step 1 checks
   it against the code, adds the test below, and adds the reply wording once Tartarus gives it (Q2). It must cover:
   - where the triggers are (the end of `config.toml`) and that `config.example.toml` is only the template;
   - what each line of a block means (`name`, `words`, `reactions`, `messages`), with a full example;
   - how to add a trigger, add a reply to an existing trigger, and remove one;
   - how to write a normal emoji and a server emoji (`<:name:ID>`), and how to find a server emoji's ID
     in Discord;
   - the rules that affect what he writes: capitals are ignored; words also match inside longer words;
     only the first matching trigger fires (so order matters); one response is picked at random; the text
     cooldown; quotes inside a reply;
   - that changes take effect after a restart, and what the start-up check says if a block is wrong;
   - a short "if something goes wrong" list (the emoji does not appear, the bot will not start).
   Every example in the guide must be valid TOML, and a cloud test must load the guide's examples to
   prove it.
2. Point to the guide from the comment above `[[triggers]]` in `config.example.toml`.
3. Text reply wording: Tartarus writes it (section 6, Q2). Put any wording he gives into
   `config.example.toml`.
4. A `{user}` placeholder in trigger replies (Q1), e.g. `Acknowledged, {user}.`
   - Fauna replaces `{user}` with a mention of the person who wrote the message. A reply without
     `{user}` is sent exactly as written.
   - That reply may ping **only that one person**: no @everyone, no roles, no one else, even if the
     reply text contains other mentions. Set `allowed_mentions` for it; all other replies keep the
     bot-wide "ping nobody" default.
   - Filling in the text is a plain function (reply text and the author's ID in, finished text out), so
     it can be tested without Discord. Nothing about the person is stored.
   - Add a section to `docs/TRIGGERS_GUIDE.md`, and update the guide's line that says replies can't ping
     anyone.
5. Choosing reaction or reply (Q2): no code change. A trigger with only `reactions` always reacts, one
   with only `messages` always replies, and one with both picks from all of them with equal chance. The
   guide must explain this clearly.

**Cloud tests:** the guide's TOML examples load and pass the config check; `{user}` is replaced with the
author's mention (also when it appears twice); a reply without `{user}` is unchanged; the allowed
mentions for a `{user}` reply permit only the author, and other replies permit no one; existing trigger
tests still pass.

**PC tests to add:** C1. Add a text reply to the `fauna` trigger in `config.toml` by following the guide,
restart, and say "fauna" a few times: sometimes 👀, sometimes the reply, never two replies within 15
seconds in one channel. C1b. Add a reply with `{user}`, restart, and trigger it: the reply mentions
you (and pings you). Put `@everyone` in a test reply too: it must not ping everyone.

### 3.2 Autocomplete on the `/mat` ticker (step 2)

As a member types in the `ticker` box, Discord asks Fauna for suggestions, and Fauna answers with
matching items. Confirmed in Discord's documentation (2026-12-12): at most **25** suggestions per answer,
and an interaction must get its first response within **3 seconds**.

- Source of suggestions: `data/materials.csv` (370 items), already loaded at start-up. No price lookup
  while typing.
- Each suggestion shows `TICKER - Readable name`, e.g. `RAT - Basic Rations`. The value filled in is the
  ticker, so `/mat` itself works exactly as in 1.0.
- Order of results for what was typed (capitals ignored), at most 25 in all:
  1. a ticker that matches exactly;
  2. tickers that start with the text;
  3. readable names that start with the text;
  4. readable names that contain the text.
  Within each group, alphabetical by ticker; no duplicates.
- An empty box suggests nothing. Suggestions start with the first letter typed (Q3).
- Typing stays free: a member can ignore the suggestions and type any ticker, as in 1.0. Unknown tickers
  still get `Unknown ticker. Please try again.`
- Autocomplete must not use the `/mat` cooldown, and does nothing while `/mat` is switched off.
- The `market` option is already a fixed dropdown of the six exchanges in 1.0. No change.
- The matching is a plain function (text in, list of `(label, ticker)` out) so it can be tested without
  Discord. The Discord part only calls it.

**Cloud tests:** exact ticker first; "rat" returns RAT before names containing "rat"; a name search
("rations") finds RAT; never more than 25 results; capitals ignored; no duplicates; empty text; text with
no match returns an empty list; it is fast enough (all 370 items searched well under the 3-second limit).

**PC tests to add:** C2. Type `/mat ra` slowly: suggestions appear and narrow as you type. C3. Pick a
suggestion: the normal `/mat` card appears. C4. Ignore the suggestions and type a full ticker: it still
works. C5. Search by name, e.g. "rations". C6. On a phone, the suggestions are readable.

### 3.3 `/faunastatus` for everyone (step 3)

In 1.0, `/faunastatus` is moderator-only. In 1.1:

- Anyone can run `/faunastatus`. The reply stays **ephemeral** (only the person who asked sees it).
- `/faunapull` and `/faunatoggle` stay moderator-only.
- Everyone sees the same report as moderators get in 1.0 (Q4).
- A per-person cooldown, like `/mat`: new config value `[cooldowns] status`, starting at 20 seconds, with
  an ephemeral "please wait" reply (Q5).
- All of `/faunastatus`'s wording (its description, its report lines and the "please wait" reply) moves
  out of `[phrases.admin]` into a new `[phrases.status]` section (Q7).
- It cannot be switched off: no new `/faunatoggle` switch (Q6).
- Move `/faunastatus` from the moderator list to the public list in `/faunahelp` (one row in the table
  in `fauna/features/help.py`), and update its descriptions in `[phrases.status]` and `[phrases.help]` so
  they no longer say "Moderators:".
- Move `/faunastatus` into its own module, `fauna/features/status.py`, since it no longer belongs with
  the moderator commands (decided by Tartarus, 2026-12-12). `/faunapull` and `/faunatoggle` stay in
  `fauna/features/admin.py`.

**Cloud tests:** a non-moderator gets the report; a moderator still gets it; `/faunapull` and
`/faunatoggle` still refuse non-moderators; the help lists show `/faunastatus` to everyone; plus the tests
for the cooldown with a fake clock (second use within 20 seconds gets the wait message; a different
person is not affected).

**PC tests to add:** C7. As a regular member, `/faunastatus` shows the report, and only you see it.
C8. As a regular member, `/faunapull` and `/faunatoggle` are still refused. C9. `/faunahelp` lists
`/faunastatus` among the public commands. C10. Run `/faunastatus` twice within 20 seconds: the second
gets a "please wait" reply only you see.

### 3.4 Final pass (step 4)

Run every cloud test. Check that `docs/MANUAL_TESTS.md` has the complete 1.1 list (C1 onward) in one
place, and that `docs/CHANGELOG.md` records every 1.1 change and decision. Then tell Tartarus the round is ready for its PC
tests, which he runs together with the 1.0 checks (B1 to B30) when he is back at the PC.

## 4. Files touched in 1.1

```
docs/TRIGGERS_GUIDE.md          new: how to add triggers by hand (first version exists; checked in step 1)
fauna/features/triggers.py      {user} in replies (step 1)
config.example.toml             trigger comment points to the guide; status cooldown; [phrases.status]; any new wording
fauna/features/mat.py           ticker autocomplete (step 2)
fauna/features/status.py        new: /faunastatus moved here and opened to everyone (step 3)
fauna/features/admin.py         /faunastatus removed (step 3)
fauna/features/help.py          /faunastatus moves to the public list (step 3)
tests/                          new tests for each step
docs/MANUAL_TESTS.md            new "Fauna 1.1" section, C1 onward
docs/CHANGELOG.md               an entry for every change, in the same commit
```

## 5. Build order

**Step 1: Word triggers guide and `{user}`** (section 3.1). Reply wording (Q2) can come later.

**Step 2: `/mat` autocomplete** (section 3.2).

**Step 3: Public `/faunastatus`** (section 3.3).

**Step 4: Final pass** (section 3.4).

## 6. Questions to settle

Ask at the step shown and record the answer here, with the date.

1. **`{user}` in replies (settled 2026-12-12): yes, in 1.1** (step 1, section 3.1 item 4).
2. **Reaction or reply (settled 2026-12-12):** Tartarus controls it by which list he fills in. Any choice
   after that has equal chance. No code change. **Still open (can come later):** the reply wording for
   the `fauna` and `insitor` triggers.
3. **Empty ticker box (settled 2026-12-12):** show nothing until the first letter is typed.
4. **`/faunastatus` report (settled 2026-12-12):** members see the same report as moderators.
5. **`/faunastatus` cooldown (settled 2026-12-12):** yes, per person, like `/mat`.
6. **`/faunastatus` switch (settled 2026-12-12):** no; it cannot be switched off.
7. **`/faunastatus` wording (settled 2026-12-12):** it gets its own `[phrases.status]` section.

## 7. Never do these

The hard rules in `CLAUDE.md` apply (see section 2). In addition:

- Never DM anyone.
