# Fauna 1.4 build brief

This is the specification for building **Fauna 1.4** with Claude Code. Each build round gets a new
brief that replaces the previous one. The 1.3 brief is kept in the Git history (it is the version of
this file in commit `db3d9ff`).

Source: everything marked "Ready for a brief" in the "Fauna Feature Plan" (a Claude Doc): section 7 and the
three fixes and small updates, agreed with Tartarus. The points the plan did not settle are in section 5.

| | |
|---|---|
| Version being built | 1.4 |
| Starts from | `main` with all of 1.3 (293 cloud tests pass; PC tests passed 2026-12-26) |
| Brief written | 2026-12-27 |
| Status | **Built on 2026-12-27**, with Tartarus's go-ahead for the whole round. PC tests F1 to F19 are still to do |

## 0. How to work through this brief

1. Before writing any code, read the files in the "Read first" list in `CLAUDE.md`. All of its rules apply,
   and so do the design rules in `docs/DESIGN_DOC.md`.
2. Build the steps in section 4 **in order**. Step 1 decides where the setting of step 3 goes, and step 3
   shares code with step 2.
3. No new packages. Nothing beyond this brief is added.

**Two kinds of checks.** Cloud tests (Part A) are run by Claude during each step; the step is not finished
until they pass. PC tests (Part B) are run by Tartarus, all together at the end of the round. They go in a new
"Fauna 1.4" section at the end of `docs/MANUAL_TESTS.md`, numbered F1, F2, F3 and so on.

**End of each step:** follow the list in `CLAUDE.md`. The design doc is updated once for the round
(section 2.5 lists what that must cover).

## 1. What 1.4 adds

| Step | Feature | In the plan | Settings change? |
|---|---|---|---|
| 1 | Separate token and server files | Fixes and small updates | Yes: the settings are split over three files |
| 2 | Signed Archive responses | Fixes and small updates | Yes: two new lines in `[phrases.arch]` |
| 3 | Archive editor role | Fixes and small updates | Yes: optional `[roles] archive_editor`, new and changed wording |
| 4 | MAT emoji reactions | Section 7 | No, but a new file: `data/mat_emojis.csv` |
| 5 | Final pass | | |

Everything else keeps working exactly as in 1.3.

## 2. The features

### 2.1 Separate token and server files (step 1)

Today `config.toml` holds the token, the IDs and the settings. This step splits it by purpose, so the settings
can be a normal file on GitHub.

| File | On GitHub? | What it holds |
|---|---|---|
| `config.toml` | Yes | Every setting and phrase, the same for both servers, and the owner's user ID. It is `config.example.toml`, renamed, without the token and the server's IDs |
| `server.test.toml` | Yes | The test server's IDs |
| `server.icon.toml` | Yes | ICON's IDs, with `0` as the placeholder for the ones not known yet |
| `server.toml` | **No, ignored** | A copy of one of those two. It decides which server Fauna runs in |
| `token.example.toml` | Yes | One line: `token = "PASTE_TOKEN_HERE"` |
| `token.toml` | **No, ignored** | The same line with the real token |

- A server file has the sections `[discord]` (`guild_id`), `[channels]` (`welcome`, `rules`, `admin`,
  `reports`) and `[roles]` (`moderator`). `docs/DESIGN_DOC.md` section 6 has ICON's welcome, rules and admin
  channels and moderator role. Its server ID and reports channel are not known yet.
- Fauna runs in one server at a time. Support for several is not wanted, and neither is printing the server's
  name at start-up.

**Starting.** `load_config` in `fauna/config.py` reads the three files, checks them, and joins them into the same
settings table as today, so the features do not change. Fauna stops with a plain explanation when:

- a file is missing: the message says which file to copy and what to name the copy;
- a file is damaged. For `token.toml` the message only says what the file should look like. It never repeats
  anything from the file, not even Python's own error text;
- an ID in `server.toml` is still the placeholder `0`;
- a section is in the wrong file: `[discord]`, `[channels]` and `[roles]` belong only in `server.toml`, and
  `server.toml` holds nothing else. Otherwise two files could disagree;
- **a token is in a file that goes to GitHub:** a `token` line in `config.toml` or any server file, or a
  `token.example.toml` without its placeholder. The message says to move it to `token.toml`, and to reset the
  token if the file was already uploaded. It never shows the token.

The placeholder token is still refused last, after all other start-up checks, so the start-up run in the cloud
keeps checking everything. If several files have problems, they are all listed at once.

Messages that tell people to check an ID name `server.toml`. The message for a refused token names `token.toml`.

**The first update needs care.** Git replaces Tartarus's old, ignored `config.toml` **without any warning**,
with his token and customized wording in it. The first-run guide, the PC test list, the change log and the pull
request must all say to do this, in this order:

1. **Before pulling,** copy `config.toml` to a folder outside the project.
2. Pull, and copy `server.test.toml` to `server.toml`.
3. Copy `token.example.toml` to `token.toml` and paste in the token from the saved copy.
4. Put any customized settings from the copy into the new `config.toml` on GitHub, never the token.
5. Once Fauna starts normally, delete the copy, because it still holds the token.

**Documents:** `CLAUDE.md` (the token rule, "Never commit", the commands, the layout), `docs/FIRST_RUN.md`,
`docs/TRIGGERS_GUIDE.md`, `docs/MANUAL_TESTS.md`.

**Cloud tests:** the committed files load together; each file missing, damaged, and with a placeholder; a token
in each wrong file; a section in the wrong file; the token never appears in any message; `server.test.toml` and
`server.icon.toml` have the same set of IDs; `.gitignore` covers `token.toml` and `server.toml`, and no longer
covers `config.toml`.

**PC tests to add:** F1 (the update steps above, then Fauna starts), F2 (without `token.toml`, and without
`server.toml`, she stops with a clear message), F3 (`git status` lists neither file).

### 2.2 Signed Archive responses (step 2)

`/arch` shows who submitted a response and who last edited it, in Discord's small subtext:

```
The response, exactly as saved.
-# Submitted by Ana · Last edited by Ben
```

- It stays a normal message, not an embed, so images and link previews still show.
- **Submitted by** is the person who used `/archadd`. It never changes, also not when the response is renamed.
- **Last edited by** is the person who last used `/archedit` on it. It is left out until the first edit.
- **Too long:** if the text and the names do not fit in 2,000 characters together, Fauna posts the response in
  full, and the names in a second message right below. If only that second message fails, it goes in the
  log and nobody is told that the response failed.
- **Names:** Fauna saves each person's Discord ID and their server name at that moment. She shows their current
  server name, or the saved one if they have left. Formatting characters in a name are escaped.
- **Pings:** none, in either message.
- **Older responses** have no names. They are posted without the extra line; after an edit they show only
  "Last edited by".
- **Storage:** `data/archive.json` gains `submitted_by` and `edited_by`, each with an `id` and a `name`, and left
  out when unknown. Files from 1.3 load unchanged. A damaged name entry is treated like any other damage:
  Fauna stops, and leaves the file alone.

**New wording** in `[phrases.arch]`: `submitted_by` = `Submitted by {name}`, `edited_by` =
`Last edited by {name}`. The ` · ` between them and the `-# ` before them are in the code.

**Cloud tests:** names after adding, editing, editing again and renaming, each surviving a reload; a 1.3 file; a
damaged entry; a current name, and the saved one for someone who left; formatting characters in a name; no
pings; exactly 2,000 characters together, and one more; a second message that fails.

**PC tests to add:** F4 (add and post), F5 (edit, by someone else if possible), F6 (a response from before the
update), F7 (a response of nearly 2,000 characters), F8 (a response that is only an image link: Discord may now
show the link above the picture).

### 2.3 Archive editor role (step 3)

A second role, for trusted members who are not moderators. It is an optional line in the server files:

```toml
[roles]
moderator = 1579104065642569829
archive_editor = 123456789012345678
```

Both server files have the line switched off with a `#` in front, until Tartarus has a role for it.

- Editors can use `/archadd`, `/archedit` and `/archremove` on any response, and nothing else that is for
  moderators. The role is checked again when a form is sent, as for moderators.
- Nothing changes for moderators, who do not need the role. Without the line, only moderators can change the
  Archive.
- `/faunahelp` gives an editor who is not a moderator a second message, with only those three commands.

**Wording:** the three descriptions start with `Moderators and Archive editors:` instead of `Moderators:`. New
lines: `[phrases.arch] refused` = `Sorry, this command is for moderators and Archive editors only.` and
`[phrases.help] editor_header` = `**Archive editor commands**`.

**Cloud tests:** an editor can use all three and is refused `/faunapull` and `/faunatoggle`; the role taken away
while a form is open; no setting; a setting that is not an ID; the help for an editor, for a moderator who is
also an editor, and for the owner as an editor.

**PC tests to add:** F9 (an editor can change the Archive), F10 (and nothing else), F11 (the help), F12 (a regular
member is still refused).

### 2.4 MAT emoji reactions (step 4)

When a message names a MAT, Fauna reacts with that MAT's emoji. New file: `fauna/features/matemojis.py`.

**The list** is `data/mat_emojis.csv`. Tartarus edits it by hand, and it is on GitHub. Two columns: `triggers`
(the ticker and any common names, separated by semicolons) and `emoji`. The code below is made up:

```
triggers,emoji
RAT; rations,<:rat:123456789012345678>
```

It starts with the examples from the plan (RAT, DW, GRN, ALE, BEA) and **no emoji codes**, because the real ones
are not known yet. Never make codes up in the real file.

- **Matching:** the ticker or name on its own, in any capitals. No letter directly before it, and no letter or
  number directly after it. So `500 rat`, `RAT.IC1`, `rat/dw`, `500rat` and `_rat_` match; `great`, `operation`,
  `rats` and `rat2` do not. Python's `\b` would miss `500rat` and `_rat_`.
- **Common names** follow the same rule and can be several words. Only the exact form in the file counts.
- **At most 5** MAT reactions per message, in the order the MATs appear in it. The same emoji is added once.
- **Word triggers** in `config.toml` do not change, and can react to the same message. There is no cooldown.
- Bots and messages from outside the one server are ignored. No message is stored.
- **The emoji** is a server emoji (`<:name:ID>`, or `<a:name:ID>` when animated) or a normal one.
- **Mistakes:** a row she cannot read is skipped and noted in the log with its line number. The other rows keep
  working. A row whose emoji is still empty is skipped without an error. If the whole file is missing or
  cannot be read, that is logged and only this feature does nothing.
- At start-up she prints one line: how many MATs have an emoji, and how many still wait for one.
- She reads the file only when she starts, so a change needs a restart.
- **Switch:** `matemojis` in `/faunatoggle`. (Renamed to `ticker-emojis` on 2027-01-01; see the change log.)
- A reaction that fails is logged with the emoji and Discord's reason. The others still go ahead.

Emoji IDs belong to one server's emojis, so the file needs ICON's codes before going live.

**Cloud tests:** every matching example above, in capitals and not; names of several words; the order, the limit
of 5 and doubled emojis; each kind of bad row; an empty emoji; a missing or unreadable file; a file saved by
Excel (with its invisible marker at the start); the committed file; bots, other servers and the switch; a failed
reaction.

**PC tests to add:** F13 (fill in codes and see the start-up line), F14 (reactions, and words that must not
react), F15 (common names), F16 (six MATs in one message), F17 (together with the `fauna` trigger), F18 (a broken
row), F19 (switched off and on again).

### 2.5 Final pass (step 5)

Run every cloud test and the start-up run. Check that `docs/MANUAL_TESTS.md` has the whole F list and that its
older tests no longer describe the old files, and that `docs/CHANGELOG.md` has every change. Open one pull
request into `main`, starting with the warning about the first update.

The design doc update covers these:

- **Settings, IDs and security (sections 6, 8, 9, 11 and 14):** the three files, and where the token lives.
- **What Fauna stores (section 7):** the Archive now names who wrote and edited each response. The text there
  says that nothing is kept per person, which is no longer true.
- **The Archive (3.10), moderator commands (3.3) and help (3.7):** the names, the new role and the new switch.
- **MAT emoji reactions:** a new section 3.12, and a row in section 2.
- **Open questions (section 15):** ICON's MAT emoji codes.

## 3. Files touched in 1.4

```
config.toml                     renamed from config.example.toml, now on GitHub (step 1)
server.test.toml                new (step 1)
server.icon.toml                new (step 1)
token.example.toml              new (step 1)
.gitignore                      token.toml and server.toml instead of config.toml (step 1)
fauna/config.py                 reads, checks and joins the three files (step 1)
fauna/__main__.py               the new messages (step 1); loads the emoji list (step 4)
fauna/bot.py                    messages name server.toml (step 1); plugs in step 4
fauna/features/arch.py          names (step 2), editors (step 3)
fauna/features/help.py          the editors' message (step 3)
fauna/features/matemojis.py     new (step 4)
fauna/features/admin.py         the new switch (step 4)
data/mat_emojis.csv             new (step 4)
tests/                          new tests for each step
CLAUDE.md                       token rules, commands and folder layout
docs/FIRST_RUN.md, docs/TRIGGERS_GUIDE.md, docs/MANUAL_TESTS.md
docs/CHANGELOG.md               an entry for every change, in the same commit
docs/DESIGN_DOC.md              describes what was built (step 5)
```

## 4. Build order

1. Separate token and server files (section 2.1)
2. Signed Archive responses (section 2.2)
3. Archive editor role (section 2.3)
4. MAT emoji reactions (section 2.4)
5. Final pass (section 2.5)

## 5. Answers and choices

**Needed from Tartarus, but not for the build:**

- the MAT emoji codes, by the PC tests (test server) and before going live (ICON's);
- ICON's server ID and private reports channel ID, before going live.

**Chosen while writing this brief.** The plan leaves these open. Build them as written unless Tartarus changes
them:

- ICON's known IDs are filled in from the design doc. An unknown one is `0`.
- A section in the wrong file stops Fauna, and `token.example.toml` is also checked for a real token.
- The switch is called `matemojis`. (Renamed to `ticker-emojis` on 2027-01-01.)
- Normal emojis work in the MAT list too, not only server emojis.
- A row without an emoji yet is not an error.
- Someone who edits their own response is named twice, as submitter and as last editor.
- All the new wording above.
