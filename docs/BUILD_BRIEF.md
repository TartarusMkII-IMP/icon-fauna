# Fauna 1.1 build brief

This is the specification for building **Fauna 1.1** with Claude Code. Each build round gets a new
brief that replaces the previous one. The 1.0 brief is kept in the Git history (it is the version of
this file in commit `acdcb89`).

Sources: sections 2, 3 and 4 of the "Fauna 1.1 Feature Plan" (a Claude Doc), and Tartarus's answers
recorded in section 6 below. Fauna 1.0 as built is described in `docs/DESIGN_DOC.md`.

| | |
|---|---|
| Version being built | 1.1 |
| Starts from | `main` with all of 1.0 (140 cloud tests pass, 2026-12-12) |
| Brief written | 2026-12-12 |

## 0. How to work through this brief

1. Read `CLAUDE.md` first, then `docs/DESIGN_DOC.md` (what 1.0 does), then this whole brief, before
   writing any code. Where they disagree about 1.1, **this brief wins**. If this brief and `CLAUDE.md`
   seem to disagree, stop and ask Tartarus.
2. Build the steps in section 5 **in order**. Do not start a step until the previous one is finished and
   Tartarus has said to continue.
3. Any question in section 6 marked **open** must be answered by Tartarus before the step that needs it.
   Do not guess.
4. Tartarus is new to coding. Explain every step in plain language.
5. Do not add features beyond this brief. New ideas go in `docs/IDEAS.md`.

### 0.1 Two classes of tests

Work does not wait for Tartarus's PC. Every step has two kinds of checks:

| Class | Who runs it | When |
|---|---|---|
| **Cloud tests** (Part A) | Claude, alone, in the cloud sandbox: `python -m pytest` plus a start-up run | During the step. The step is not finished until they pass |
| **PC tests** (Part B) | Tartarus, on his PC, with the test bot in the test server | All together, at the end of the round, when Tartarus is back at the PC |

- Each step adds its PC tests to **one list**: the "Fauna 1.1" section at the end of
  `docs/MANUAL_TESTS.md`, numbered C1, C2, C3 and so on. Never scatter them.
- At the end of each step, say which C items it added. Do not ask Tartarus to run them yet.
- Testing everything at the end is harder than testing step by step, so make each C item say exactly
  what to do and what he should see.

### 0.2 End of each step

Run the cloud tests, summarize in a few plain sentences what was built and what the tests proved,
update `docs/DESIGN_DOC.md` (the feature's description moves into its sections 2 and 3, and a line goes
in the decision log), commit with a clear message, and ask Tartarus whether to push (to the working
branch, never straight to `main`) and whether to continue.

## 1. What 1.1 adds

| Step | Feature | Plan section | Code change? |
|---|---|---|---|
| 1 | A how-to guide for word triggers, so Tartarus can add triggers and replies by hand | 2 | Only if Tartarus picks the `{user}` option (section 6, Q1) |
| 2 | Autocomplete on the `/mat` ticker | 3 | Yes |
| 3 | `/faunastatus` for everyone | 4 | Yes |
| 4 | Final pass: all cloud tests, the PC test list, the docs | | No |

Everything in 1.0 keeps working exactly as before unless a step below says otherwise.

## 2. Unchanged rules

All the hard rules in `CLAUDE.md` still apply: no AI, prices only from refined-prices, store almost
nothing, ignore bots, one copy per token, no DMs, the token only in `config.toml`, every phrase in
`config.toml`, errors only in `logs/errors.log`, each feature in its own module with plain testable
functions apart from the Discord calls. No new dependencies are needed for 1.1; ask before adding any.

The "store almost nothing" rule is under review in the plan (section 8). Until Tartarus decides,
1.1 stores nothing new.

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
   it against the code, adds the test below, and updates it if Q1 or Q2 change anything. It must cover:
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
4. Only if Tartarus answers yes to Q1: a `{user}` placeholder in trigger messages, which becomes a
   mention of the person who wrote the message (allowed_mentions: that person only). The bot still
   stores nothing.

**Cloud tests:** the guide's TOML examples load and pass the config check; if `{user}` is built: the
placeholder is filled in and only that person can be pinged; existing trigger tests still pass.

**PC tests to add:** C1. Add a text reply to the `fauna` trigger in `config.toml` by following the guide,
restart, and say "fauna" a few times: sometimes 👀, sometimes the reply, never two replies within 15
seconds in one channel. (If `{user}` is built, add a C item for it.)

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
- An empty box suggests nothing (or the first 25 alphabetically; see Q3).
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
- What members see, a cooldown, and whether moderators can switch it off depend on Q4 to Q6. Until
  answered, assume: the same report for everyone, a 20-second per-person cooldown (new config value
  `[cooldowns] status`), and a new `faunastatus` switch in `/faunatoggle` that starts on.
- Move `/faunastatus` from the moderator list to the public list in `/faunahelp` (one row in the table
  in `fauna/features/help.py`), and update its descriptions in `[phrases.admin]` and `[phrases.help]` so
  they no longer say "Moderators:".
- Consider moving `/faunastatus` into its own module (`fauna/features/status.py`), since it no longer
  belongs with the moderator commands. Propose it to Tartarus first.

**Cloud tests:** a non-moderator gets the report; a moderator still gets it; `/faunapull` and
`/faunatoggle` still refuse non-moderators; the help lists show `/faunastatus` to everyone; plus the tests
for whatever Q4 to Q6 decide (shorter report, cooldown, switch).

**PC tests to add:** C7. As a regular member, `/faunastatus` shows the report, and only you see it.
C8. As a regular member, `/faunapull` and `/faunatoggle` are still refused. C9. `/faunahelp` lists
`/faunastatus` among the public commands. (Plus a C item for the cooldown or switch, if built.)

### 3.4 Final pass (step 4)

Run every cloud test. Check that `docs/MANUAL_TESTS.md` has the complete 1.1 list (C1 onward) in one
place, and that `docs/DESIGN_DOC.md` describes 1.1. Then tell Tartarus the round is ready for its PC
tests, which he runs together with the 1.0 checks (B1 to B30) when he is back at the PC.

## 4. Files touched in 1.1

```
docs/TRIGGERS_GUIDE.md          new: how to add triggers by hand (first version exists; checked in step 1)
config.example.toml             trigger comment points to the guide; any new wording or cooldown
fauna/features/triggers.py      only if {user} is built (step 1)
fauna/features/mat.py           ticker autocomplete (step 2)
fauna/features/admin.py         /faunastatus opened to everyone (step 3), or a new status.py
fauna/features/help.py          /faunastatus moves to the public list (step 3)
tests/                          new tests for each step
docs/MANUAL_TESTS.md            new "Fauna 1.1" section, C1 onward
docs/DESIGN_DOC.md              updated at the end of each step
```

## 5. Build order

**Step 1: Word triggers guide** (section 3.1). Needs Q1 answered; Q2 can come later.

**Step 2: `/mat` autocomplete** (section 3.2). Needs Q3.

**Step 3: Public `/faunastatus`** (section 3.3). Needs Q4 to Q6.

**Step 4: Final pass** (section 3.4).

## 6. Questions to settle

Ask at the step shown and record the answer here, with the date.

1. **Step 1, open.** Should trigger replies be able to name the person, e.g. `Acknowledged, {user}.`?
   That is a small code change. Without it, replies are fixed text.
2. **Step 1, open (can come later).** The text replies for the `fauna` and `insitor` triggers, in Fauna's
   voice. Also: should replies be rarer than reactions? Today every response in a trigger has an equal
   chance, so one reaction plus two replies means a reply two times in three. Making replies rarer would
   be a code change.
3. **Step 2, open.** When the ticker box is empty, show nothing, or the first 25 items alphabetically?
4. **Step 3, open.** Do members see the same report as moderators, or a shorter one (for example
   without the list of feature switches)?
5. **Step 3, open.** Should `/faunastatus` have a per-person cooldown, like `/mat`?
6. **Step 3, open.** Now that it is public, should moderators be able to switch `/faunastatus` off with
   `/faunatoggle`, like the other public commands?

## 7. Never do these

- Never use or add an AI/LLM feature.
- Never DM anyone.
- Never store or log message content, member lists or command history.
- Never call FIO or any other price source.
- Never put the token anywhere except `config.toml`.
- Never commit anything listed as ignored in `CLAUDE.md`.
- Never run two copies of the bot on one token.
