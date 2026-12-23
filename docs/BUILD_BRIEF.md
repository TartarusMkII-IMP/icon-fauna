# Fauna 1.3 build brief

This is the specification for building **Fauna 1.3** with Claude Code. Each build round gets a new
brief that replaces the previous one. The 1.2 brief is kept in the Git history (it is the version of
this file in commit `cf7f7a2`).

Source: sections 5, 15 and 16 of the "Fauna Feature Plan" (a Claude Doc), agreed with Tartarus. The few
points the plan does not settle are listed in section 5.

| | |
|---|---|
| Version being built | 1.3 |
| Starts from | `main` with all of 1.2 (203 cloud tests pass; PC tests passed 2026-12-22) |
| Brief written | 2026-12-23 |
| Status | **Not started. Do not build until Tartarus says so.** The `/mat` image card was added as step 3 on 2026-12-23, at his request |

## 0. How to work through this brief

1. Before writing any code, read the files in the "Read first" list in `CLAUDE.md`. All of its rules apply,
   and so do the design rules in `docs/DESIGN_DOC.md`.
2. Check section 5 for questions that are still open, and ask Tartarus about them.
3. Build the steps in section 4 **in order**. No feature depends on another.
4. Step 3 needs one new package, Pillow, which Tartarus has approved. Steps 1 and 2 need none: discord.py
   2.7.1 already supports forms (Discord calls them "modals") and right-click commands ("context menus").
   Nothing beyond this brief is added.

**Two kinds of checks.** Cloud tests (Part A) are run by Claude during each step; the step is not finished
until they pass. PC tests (Part B) are run by Tartarus, all together at the end of the round. They go in
one list, a new "Fauna 1.3" section at the end of `docs/MANUAL_TESTS.md`, numbered E1, E2, E3 and so on.
Each one says exactly what to do and what he should see.

**End of each step:** follow the list in `CLAUDE.md`. The offer to update the design doc is made once for
the round, not once per step (section 2.4 lists what it must cover).

## 1. What 1.3 adds

| Step | Feature | Plan section | `config.toml` change? |
|---|---|---|---|
| 1 | Archive: canned responses made by moderators | 15 | Yes: `[cooldowns] arch`, `[phrases.arch]`, new lines in `[phrases.help]` |
| 2 | Private reports to moderators | 16 | Yes: `[channels] reports`, `[cooldowns] report`, `[phrases.report]`, a new line in `[phrases.help]` |
| 3 | `/mat` image card | 5 | Yes: new lines in `[phrases.mat]` |
| 4 | Final pass | | |

Everything else keeps working exactly as in 1.2.

## 2. The features

### 2.1 Archive (step 1)

Moderators save ready-made replies from inside Discord, and anyone can have Fauna post one. This is
separate from the word triggers, which stay as they are. New file: `fauna/features/arch.py`.

| Command | Who | What it does |
|---|---|---|
| `/arch [name]` | Everyone | Posts that response in the channel, for everyone to see |
| `/archlist` | Everyone | Lists the names of all responses, and no word triggers. Only the person who asked sees it |
| `/archadd` | Moderators | Opens a form with two boxes: a name and the response text |
| `/archedit [name]` | Moderators | Opens the same form with the current name and text filled in |
| `/archremove [name]` | Moderators | Deletes that response |

**Rules for all five**

- A change takes effect right away, with no restart.
- Any moderator can edit or remove any response, including one another moderator made.
- Anyone else who uses a moderator command gets the existing refusal (`[phrases.admin] refused`). Check the
  role again when a form is submitted.
- Every reply is ephemeral (only the person sees it), except the response that `/arch` posts.
- `/faunatoggle` gets a new feature, `arch`, which switches off all five. The saved responses are kept.
- `/faunahelp` lists `/arch` and `/archlist` for everyone, and the other three for moderators.

**Names and texts**

- A name is 1 to 50 characters and a text is 1 to 2,000, the most a normal Discord message holds. The form
  enforces both. Spaces at the ends are removed, and a name or text of only spaces is refused.
- Capitals are ignored when finding a name or checking whether it is taken. The name is shown as typed.
- Two responses cannot share a name, whether through adding or renaming. Nothing is saved in that case.
- If a submitted form cannot be saved, Fauna sends the typed text back in a second private message, so it
  can be copied. (The reason and a full 2,000-character text do not fit in one message.)
- If a response was removed while someone had its edit form open, submitting says it no longer exists.
- If two moderators edit the same response at once, the last one to submit wins.

**Suggestions while typing** (`/arch`, `/archedit`, `/archremove`): they work like `/mat`'s. Capitals are
ignored, with up to 25 names in this order: exact match, names starting with the text, names containing it,
alphabetical within each group. For the empty box, see question 2 in section 5. There are none while the
feature is off. Discord also lets people send a name that was not suggested, so an unknown name gets a
private failure message.

**Posting**

- `/arch` has a cooldown of 20 seconds per person (`[cooldowns] arch`). As with `/mat`, an unknown name also
  starts it. The other four commands have none.
- A response cannot ping anyone: not @everyone, a role or a person.

**The list:** names in alphabetical order, one per line, with Discord formatting characters in them escaped.
If they do not fit in one 2,000-character message, the rest go in further private messages, split between
lines.

**Storage:** `data/archive.json`, separate from `data/state.json`.

- It holds only each response's name and text. It does not record who wrote it.
- Write it the safe way `state.py` does: a temporary file first, then swapped in.
- If saving fails, the old list stays in use, the moderator is told, and the error goes in the log.
- No file yet means an empty Archive.
- **A damaged file must never be overwritten**, because the moderators' work is in it. Fauna stops at
  start-up with a plain explanation that names the file, as she does for a bad `materials.csv`.
- Add it to `.gitignore`, and to the "Never commit" rule in `CLAUDE.md`.

**Default wording** (`[phrases.arch]`, besides the command and box descriptions):

| Setting | Default text |
|---|---|
| `add_title` / `edit_title` | `Add a response` / `Edit a response` |
| `name_label` / `text_label` | `Name` / `Response text` |
| `added` / `edited` / `removed` | `{name} is now in the archive.` / `{name} is updated.` / `{name} is removed from the archive.` |
| `unknown` | `There is no response with that name in the archive.` |
| `name_taken` | `The archive already has a response with that name. Nothing was saved.` |
| `blank` | `A response needs a name and a text. Nothing was saved.` |
| `not_saved` | `I could not save that change. Please try again.` |
| `post_failed` | `I could not post that response.` |
| `list_header` / `list_empty` | `**Archive**` / `The archive is empty.` |
| `cooldown` | `Please wait {seconds} more seconds before using /arch again.` |

**Cloud tests:** add, edit, rename and remove, each surviving a reload; the name and text rules, including a
taken name with other capitals; a refused form returns the typed text; non-moderators are refused on all
three commands and on submitting a form; suggestion order and the limit of 25; an unknown name; `/arch` is
public and can ping nobody; the cooldown; a list longer than one message; the switch; a missing file, a
damaged file (left untouched) and a failed save; every help message still fits in 2,000 characters.

**PC tests to add:** E1 (add a response, then post it without a restart), E2 (suggestions, also on a phone),
E3 (edit and rename), E4 (remove), E5 (`/archlist`), E6 (a response containing `@everyone` and the moderator
role pings nobody), E7 (a regular member is refused on the three moderator commands), E8 (cooldown),
E9 (switched off and on again), E10 (responses are still there after a restart).

### 2.2 Private reports to moderators (step 2)

A member sends a report to a private moderator channel they cannot see, without anyone else in the server
noticing. New file: `fauna/features/report.py`.

**Two ways to start one.** Both open the same private form:

- `/report`, in any channel where the member can use Fauna's commands;
- right-click a message (press and hold on a phone) > **Apps** > **Report to moderators**.

The form has one box, for what happened (1 to 1,500 characters; a report of only spaces is refused with a
private message). Above it, the form says that moderators will see who sent the report.

**What Fauna posts** in the reports channel, as one message:

- a ping of the moderator role (`[roles] moderator`) and a short line;
- a card (embed) with the report text, who sent it (a mention plus the username, since a mention alone can
  show as a bare number), the channel it was sent from, and the time in each reader's local time;
- for a reported message, a second card: a copy of its text, who wrote it, when, and a link to it. The copy
  stays readable if the original is deleted. A message without text says so. Attached files are not copied;
  the card says how many there were.

The member then gets a private confirmation. They need no access to the reports channel.

**The reports channel** is a new setting, `[channels] reports`. On the test server it is
`1585141648738877532`. It is **not** `[channels] admin`, which everyone can see: nothing private may ever be
posted there. Fauna needs View Channel, Send Messages, Embed Links and Mention Everyone in the reports
channel. Without the last one, Discord posts the report but does not notify a role that is set as not
mentionable.

> **Not confirmed by Tartarus (question 1 in section 5):** at start-up, Fauna refuses to start, with a plain
> explanation, if `[channels] reports` and `[channels] admin` are the same ID. This stops a copy-paste slip
> from making reports public. It can be dropped without affecting the rest.

**Pings:** only the moderator role. Allow that one role on the message, and keep everything a member typed,
and the copied message, inside the cards, where Discord never pings.

**Cooldown:** 60 seconds per person (`[cooldowns] report`), shared by both ways. It is checked before the
form opens, so nobody types a report only to have it refused. It starts when a report is delivered.

**Failed delivery:** if the channel is missing, Fauna may not post there, or Discord cannot be reached, she
tells the member privately that the report was not delivered and includes their text so they can copy it.
A failed report starts no cooldown. The member must never see the confirmation unless the post succeeded.

**Privacy**

- Fauna saves nothing about reports. The reports channel is the only record.
- The error log says only that a report could not be delivered, with the channel ID and the kind of error.
  It never holds the report, the copied message, or who was involved.
- **Do not send reports with `post_admin` in `bot.py`:** it posts in the public channel, and it writes
  the full text to the error log when posting fails.

**On and off:** `/faunatoggle` gets a new feature, `report`, covering both ways. It is checked before the
form opens; a form already open can still be sent. `/faunahelp` lists `/report` for everyone, and its
description mentions the right-click way.

**Discord limits to build for**

- All cards on one message may hold 6,000 characters together. A copied message can be up to 4,000 long,
  which is why the report stops at 1,500. Shorten the copy (ending in `…`) if the total would still go over.
- Discord wants an answer within 3 seconds, and posting may take longer. On submit, answer with a private
  "working on it" (`defer`) first, then post, then send the result.
- The test that every command has a help line looks at all registered commands. The right-click command is
  not a slash command, so limit that test to slash commands.

**Default wording** (`[phrases.report]`, besides the labels on the cards):

| Setting | Default text |
|---|---|
| `description` | `Send a private report to the moderators.` |
| `menu_name` | `Report to moderators` |
| `form_title` | `Report to moderators` |
| `form_notice` | `Only the moderators will read this. They will see that you sent it.` |
| `text_label` | `What happened?` |
| `posted` | `{role} A new report has arrived.` |
| `delivered` | `Report delivered to the moderators.` |
| `not_delivered` | `I could not deliver your report. Please contact a moderator another way.` |
| `blank` | `The report was empty. Nothing was sent.` |
| `cooldown` | `Please wait {seconds} more seconds before sending another report.` |

**Cloud tests:** both ways deliver to the reports channel and never to the admin channel; the card contents,
for a plain report and a reported message; a message with no text, with files, and of 4,000 characters
together with a 1,500-character report; only the moderator role can be pinged, even if the report or the
copied message contains `@everyone` or other mentions; every reply to the member is private; each kind of
failed delivery gives the right message, no confirmation and no cooldown; the error log holds none of the
report or the people involved; the cooldown is shared by both ways; the switch covers both; the start-up
check on equal channel IDs, if confirmed.

**PC tests to add**, sent by a regular member who cannot see the reports channel: E11 (`/report`: delivered,
moderators pinged, nothing visible in the channel it was sent from), E12 (right-click on a message), E13 (the
same on a phone), E14 (delete the reported message: the copy is still readable), E15 (a report and a reported
message containing `@everyone` ping nobody extra), E16 (cooldown), E17 (take away Fauna's permission to post
in the reports channel: the member is told it was not delivered), E18 (switched off and on again), and
E19 (the same ID for both channels: Fauna does not start and explains why), if that check is confirmed.

### 2.3 `/mat` image card (step 3)

`/mat` answers with a picture instead of a list of numbers. The commands, the lookup, the cooldown and the
private failure messages do not change. New file: `fauna/matcard.py`, which only draws and knows nothing
about Discord. `fauna/features/mat.py` calls it.

**The approved design** is `mockups/v5/mat_card_v5_wheat_C.png` in the project's shared files
(`/mnt/project-files/`), drawn by `mat_card_mockup_v5.py` next to it. Match that picture. The script is a
mockup, not bot code: reuse its drawing and its measurements, but write the module to this repo's standards.
If you cannot open those files, ask Tartarus for them before starting this step.

**The reply** is still one public embed with the soft green side colour. From top to bottom:

1. the stale warning, if there is one, worded as today;
2. one small line of text, for screen readers and Discord search:
   `RAT.IC1 | 7d avg. - 229.88 | 10% d.vol. - 8,182.41`;
3. the picture, attached to the reply and shown by the embed;
4. today's footer, with the update time in each reader's local time.

The embed's title and its number fields go away, because the picture shows them.

**The picture** is a PNG of 1200 x 600, drawn at double size and shrunk so that it stays sharp.

- **Banner:** the readable name, the category under it, and the ticker and exchange in a box on the right.
  Behind them are flat green and cyan diamond tiles, fading to dark behind the name. The fade reaches as far
  as the name does.
- **The tiles are scattered at random for every card** (Tartarus's choice), so two cards for the same item
  look different. Let the drawing function take an optional fixed value, so tests can repeat a pattern, and
  use its own `random.Random`, not the shared one.
- **Three numbers:** 7-day average price, 7-day volume, and estimated daily volume with the target
  (`target_share`, 10%) in smaller text under it. No other data.
- **Price strips,** one per exchange, always in this order: AI1, CI1, IC1, NC1, CI2, NC2. The last two are far
  away and rarely used. The order of the choices in `/mat` itself does not change.
- **The exchange asked for** gets a thicker strip and larger text. IC1 is ICON's home exchange: when it is
  the one asked for, its strip is gold with one long, straight ear of wheat along it. Any other exchange gets
  a cyan strip, and IC1 then looks like the rest. This does not depend on the `default_market` setting.
- **Where the strips start** is worked out for each card from that item's own prices, as in `bar_start` in
  the mockup. The strips do not start at zero, and the starting value is not shown.
- **An exchange with no trades** in 7 days, or with no entry, has an empty strip and says `no trades`. It is
  never treated as a price of 0. Use the existing `has_trades`.
- **Edges and finish:** rounded corners on a transparent background, red and blue split apart along the edge
  only (never over text), scan-lines and a soft glow.
- **Long names and large numbers** shrink to fit. An item with no category has an empty second line.

**When there is no picture**

- If the item has no trades on the exchange asked for, Fauna sends today's plain card
  (`No trades in 7d`).
- If drawing fails for any reason, she sends today's plain card with the numbers, and the error goes in the
  log. A problem with the picture must never stop `/mat` from answering. So the code and the wording for
  the plain card stay.

**Speed:** the mockup takes about 0.3 seconds per card in the cloud. Discord wants an answer within
3 seconds, and the host may be slower. Decide on the private failures first; they are answered at once, as
today. Otherwise answer with a public "thinking" (`defer`), draw in a separate thread so the rest of Fauna
keeps running, then send the result. The picture is made in memory and never saved to disk.

**New package:** `pillow==13.0.0`, pinned in `pyproject.toml`, with `uv.lock` updated by uv. Tartarus runs
`uv sync` once before the PC tests.

**Lettering:** Chakra Petch, semi-bold and bold, whose SIL Open Font License allows shipping it with Fauna.
The two files and the licence text are in `mockups/v5/fonts_ttf/`. They go in a new folder, `fauna/fonts/`,
with the licence next to them. Credit the font in `data/CREDITS.md`. Load only these files, never a font
installed on the computer.

**Permission:** give Fauna **Attach Files** as well (the invite number becomes `248896`), and say so in
`docs/FIRST_RUN.md`. It is not confirmed that Discord requires it for replies to commands; it does no harm.

**New wording** in `[phrases.mat]`. The existing lines stay, for the plain card:

| Setting | Default text |
|---|---|
| `text_line` | `{ticker}.{market} \| 7d avg. - {price} \| {percent}% d.vol. - {target}` |
| `card_price` | `7-DAY AVG PRICE` |
| `card_volume` | `7-DAY VOLUME` |
| `card_daily` | `EST. DAILY VOLUME` |
| `card_target` | `{percent}%:  {target}` |
| `card_exchanges` | `7-DAY AVG PRICE BY EXCHANGE` |
| `card_no_trades` | `no trades` |

(The `\|` in the first row is only how this table writes a plain `|`.)

**Cloud tests:** the text line, including another `target_share`; the reply has the picture, the footer and no
old fields; the stale warning still shows; the exchange order; gold only when IC1 is asked for, and cyan for
each of the others; where the strips start, for prices far apart, close together, equal, and only one known;
exchanges with no trades, empty values or no entry; the longest name in `materials.csv` and a price in the
millions stay inside their space; the picture is 1200 x 600 with transparent corners; the same fixed value
gives the same picture and no value gives different ones; no trades on the exchange asked for, and a drawing
error, both give the plain card; the private failures are still private. Also draw cards from
`tests/fixtures/all.json` for several items and **look at them** next to the approved picture.

**PC tests to add:** E20 (`/mat rat`: matches the approved picture, with the gold wheat strip), E21 (`/mat rat
nc1` and `/mat rat ci2`: thick cyan strip, no gold anywhere), E22 (the same on a phone: everything can be
read), E23 (Discord's light and dark themes: rounded corners with no box around them), E24 (the same item
twice: different tiles), E25 (an item with no trades on some exchanges, and one with none on the exchange asked
for), E26 (the typing suggestions and the private failure messages still work). Also update the older `/mat`
tests in `docs/MANUAL_TESTS.md` that describe the plain card.

### 2.4 Final pass (step 4)

Run every cloud test and the start-up run. Check that `docs/MANUAL_TESTS.md` has the whole E list, including
the note at the top about the new `config.toml` settings, running `uv sync` again, and Fauna's permissions, and
that `docs/CHANGELOG.md` has every change. Open one pull request into `main` for the round.

When you offer the design doc update, include these, which are easy to miss:

- **Backups (section 12)** says nothing Fauna stores is precious. The Archive is: `data/archive.json` is not
  in git, so it must be copied over whenever Fauna moves to another machine.
- **What Fauna stores (section 7)** gains the Archive file.
- **"Slash commands only" (sections 2 and 14)** is no longer quite true, because of the right-click command.
- **IDs (section 6) and open questions (section 15)** gain the reports channel. ICON's ID for it is not
  known yet and is needed before going live.
- **The `/mat` reply (section 3.2),** the new package, the fonts and the Attach Files permission (section 6).

## 3. Files touched in 1.3

```
fauna/features/arch.py          new: Archive (step 1)
fauna/features/report.py        new: private reports (step 2)
fauna/matcard.py                new: draws the /mat picture (step 3)
fauna/fonts/                    new folder: the two font files and their licence (step 3)
fauna/features/mat.py           sends the picture, or the plain card when there is none (step 3)
fauna/features/admin.py         the new switches: arch (step 1), report (step 2)
fauna/features/help.py          the new commands
fauna/bot.py                    plugs in both features
fauna/__main__.py               loads data/archive.json, explains a damaged one (step 1)
fauna/config.py                 checks the new settings, including Discord's length limits (below)
config.example.toml             the new settings
.gitignore                      data/archive.json (step 1)
pyproject.toml, uv.lock         Pillow (step 3)
data/CREDITS.md                 the font (step 3)
docs/FIRST_RUN.md               the Attach Files permission and the new invite number (step 3)
tests/                          new tests for each step
CLAUDE.md                       folder layout lists arch, report, matcard and fonts; "Never commit" lists data/archive.json
docs/MANUAL_TESTS.md            new "Fauna 1.3" section, E1 onward
docs/CHANGELOG.md               an entry for every change, in the same commit
docs/DESIGN_DOC.md              only once Tartarus says yes to the proposed changes
```

The start-up check already refuses command descriptions over 100 characters. Add the limits for the new
wording: 45 characters for form titles and box labels, and 32 for the right-click command's name.

## 4. Build order

1. Archive (section 2.1)
2. Private reports to moderators (section 2.2)
3. `/mat` image card (section 2.3)
4. Final pass (section 2.4)

## 5. Questions to settle

**Open, for Tartarus**

1. **Start-up check on the two channels** (section 2.2). Should Fauna refuse to start when the reports
   channel and the public admin channel have the same ID? Claude suggests yes.
2. **Empty box in `/arch`** (section 2.1). `/mat` suggests nothing until the first letter. Should `/arch` show
   the first 25 names straight away instead? Claude suggests yes: the list is short, and people do not know
   the names.

**Chosen while writing this brief.** The plan leaves these open. Build them as written unless Tartarus
changes them:

- `/archlist` shows names only, not the texts.
- The edit form can also change a response's name. Names are at most 50 characters.
- Switching `arch` off also switches off the moderators' add, edit and remove commands.
- Text from a form that could not be saved or delivered is sent back to the person who typed it.
- A damaged Archive file stops Fauna at start-up instead of starting with an empty Archive.
- A report is at most 1,500 characters, and files attached to a reported message are counted, not copied.
- When the item has no trades on the exchange asked for, or the picture cannot be drawn, `/mat` sends today's
  plain card.
- The picture's font files live in a new folder, `fauna/fonts/`.
- All the default wording in the tables above.
