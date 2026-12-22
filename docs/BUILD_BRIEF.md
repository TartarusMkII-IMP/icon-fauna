# Fauna 1.2 build brief

This is the specification for building **Fauna 1.2** with Claude Code. Each build round gets a new
brief that replaces the previous one. The 1.1 brief is kept in the Git history (it is the version of
this file in commit `cf1cb71`).

Source: sections 9, 10 and 12 of the "Fauna Feature Plan" (a Claude Doc), all agreed with Tartarus.

| | |
|---|---|
| Version being built | 1.2 |
| Starts from | `main` with all of 1.1 (176 cloud tests pass; PC tests passed 2026-12-21) |
| Brief written | 2026-12-22 |

## 0. How to work through this brief

1. Before writing any code, read the files in the "Read first" list in `CLAUDE.md`. All of its rules apply,
   and so do the design rules in `docs/DESIGN_DOC.md`.
2. Build the steps in section 4 **in order**. Tartarus gave the go-ahead for the whole round on
   2026-12-22, so there is no need to wait between steps.
3. No new packages are needed. Nothing beyond this brief is added.

**Two kinds of checks.** Cloud tests (Part A) are run by Claude during each step; the step is not finished
until they pass. PC tests (Part B) are run by Tartarus, all together at the end of the round. They go in
one list, the "Fauna 1.2" section at the end of `docs/MANUAL_TESTS.md`, numbered D1, D2, D3 and so on.
Each one says exactly what to do and what he should see.

**End of each step:** follow the list in `CLAUDE.md`. The offer to update the design doc is made once for
the round, not once per step.

## 1. What 1.2 adds

| Step | Feature | Plan section | `config.toml` change? |
|---|---|---|---|
| 1 | Private `/mat` error messages | 9 | No |
| 2 | Several triggers per message | 10 | No |
| 3 | Startup and shutdown messages | 12 | Yes: a new `[phrases.startstop]` section |
| 4 | Final pass | | |

Everything else keeps working exactly as in 1.1.

## 2. The features

### 2.1 Private `/mat` error messages (step 1)

All three `/mat` failure messages become **ephemeral** (only the person who typed the command sees them):

- `Unknown ticker. Please try again.`
- `Failed lookup: no entry for CMK.IC1.`
- `Failed lookup: price data has not been downloaded yet.`

Price cards stay public, including a card that says `No trades in 7d` or carries the stale warning. The
wording does not change. A failed lookup still starts the person's 20-second cooldown, as in 1.1.

**Cloud tests:** each of the three failures is sent ephemerally; a price card, and a "no trades" card, are
sent publicly.

**PC tests to add:** D1 (a made-up ticker), D2 (a known ticker with no entry), D3 (a normal card is still
public).

### 2.2 Several triggers per message (step 2)

In 1.1 only the first matching trigger fires. In 1.2 **every** matching trigger fires:

- Each matching trigger picks one of its own responses at random, as before.
- Every reaction picked is added, in list order. The same emoji picked twice is added once.
- **At most one text reply per message.** If several triggers pick a text reply, only the one highest in
  the list is posted. The others do nothing; they do not pick again.
- Text replies keep their cooldown per channel. While it runs, no text reply is posted, but the reactions
  still are.
- Discord allows at most 20 different emoji on one message, so anything past 20 is skipped.
- If one reaction fails, it is logged as in 1.1 and the rest still go ahead.
- Unchanged: matching, ignoring bots, the `triggers` switch, and who a `{user}` reply may ping.

Update the comments above `[[triggers]]` in `config.example.toml`, and `docs/TRIGGERS_GUIDE.md`, which both
say that only the first match fires. In `docs/MANUAL_TESTS.md`, B26 tests the old rule; change it.

**Cloud tests:** two reaction triggers both fire; a reaction and a reply both happen; two replies give only
the higher one; the cooldown blocks the reply but not the reactions; a repeated emoji is added once; no
more than 20 reactions; one failed reaction does not stop the others.

**PC tests to add:** D4 (two reactions on one message), D5 (a reaction plus one reply, never two replies).

### 2.3 Startup and shutdown messages (step 3)

Fauna posts in the admin channel (`[channels] admin`) when she comes online and when she shuts down. The
posts ping nobody. New file: `fauna/features/startstop.py`. New section `[phrases.startstop]`:

| Setting | Default text | When |
|---|---|---|
| `started` | `I am online. All systems are ready.` | A normal start, and the very first start |
| `started_after_unexpected` | `I am online again. My last shutdown was unexpected.` | The start after an unexpected stop, instead of `started` |
| `stopping` | `I am shutting down. Goodbye for now.` | A normal stop |

**Startup.** Posted once per start, when she is connected and ready. Never again when Discord drops and
restores the connection.

**Shutdown.** Two ways to stop count as normal, and both post the message:

- Ctrl+C in her window;
- the "please stop" signal (SIGTERM) that a Linux server sends for a normal stop or restart. She does not
  handle it in 1.1. Windows has no such signal, so there this part does nothing.

She waits at most 5 seconds for the shutdown message to be sent, then stops anyway. If she never got
online, she posts nothing.

**Noticing an unexpected stop.** `data/state.json` gets one new entry, `running`:

1. Once she is online: read the old value (it picks the startup message), then save `true`.
2. On a normal stop: save `false`, before posting the shutdown message, so that even a stop cut short
   counts as normal.
3. After a crash, a power cut, or closing the window with the X, it stays `true`, and the next start says so.

If she stops because of an error, she posts no shutdown message and `running` stays `true`. She cannot tell
the causes apart; the error log may say more.

There is no `/faunatoggle` switch for these messages: the plan does not ask for one.

**Cloud tests:** the right startup message for a first start, after a normal stop and after an unexpected
stop; once per start even if Discord reports "ready" twice; `running` is saved at each point and survives a
reload; Ctrl+C and SIGTERM both post the shutdown message (SIGTERM test skipped on Windows); an error posts
nothing and leaves `running` as `true`; a stop before she is online posts nothing; a post that fails or
hangs does not keep her from stopping; the start-up check names the new settings when they are missing.

**PC tests to add:** D6 (startup message), D7 (Ctrl+C), D8 (window closed with the X, then started again),
D9 (a restart after a normal stop is back to the normal message). The live server's stop signal can only be checked once she
is hosted; note it in the list as a check for that day.

### 2.4 Final pass (step 4)

Run every cloud test and the start-up run. Check that `docs/MANUAL_TESTS.md` has the whole D list and that
`docs/CHANGELOG.md` has every change. Open one pull request into `main` for the round.

## 3. Files touched in 1.2

```
fauna/features/mat.py           failure messages become private (step 1)
fauna/features/triggers.py      every matching trigger fires (step 2)
fauna/features/startstop.py     new: startup and shutdown messages (step 3)
fauna/bot.py                    plugs in startstop; notices a normal stop (step 3)
fauna/state.py                  the new "running" entry (step 3)
fauna/config.py                 checks the new phrases (step 3)
config.example.toml             trigger comments (step 2); [phrases.startstop] (step 3)
tests/                          new tests for each step
CLAUDE.md                       folder layout lists startstop
docs/TRIGGERS_GUIDE.md          the new trigger rule
docs/MANUAL_TESTS.md            new "Fauna 1.2" section, D1 onward; B26 updated
docs/CHANGELOG.md               an entry for every change, in the same commit
docs/DESIGN_DOC.md              only once Tartarus says yes to the proposed changes
```

## 4. Build order

1. Private `/mat` error messages (section 2.1)
2. Several triggers per message (section 2.2)
3. Startup and shutdown messages (section 2.3)
4. Final pass (section 2.4)

## 5. Questions to settle

None are open. All three features were agreed with Tartarus in the plan on 2026-12-21.
