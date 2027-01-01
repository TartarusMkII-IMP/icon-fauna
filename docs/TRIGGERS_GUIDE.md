# How to add word triggers by hand

A **word trigger** makes Fauna respond when someone's message contains a certain word. She either adds
an emoji reaction to the message or posts a short reply. This guide shows how to add, change and remove
triggers yourself, with no code changes.

## 1. Where triggers live

- Triggers are at the **very end of `config.toml`**, in the section headed `WORD TRIGGERS`.
- `config.toml` is on GitHub. Change it there, then pull the change to the computer that runs Fauna. Never
  put the bot token in it.
- To try something out first, you can change the copy on your PC in any plain text editor (Notepad is fine; do
  not use Word). Undo it afterwards: in GitHub Desktop, **Changes** tab, right-click `config.toml`, **Discard
  changes**. Otherwise the next update may refuse to come in.

Lines starting with `#` are comments. Fauna ignores them.

## 2. What a trigger looks like

Each trigger is one **block** that starts with `[[triggers]]` (two square brackets on each side):

```toml
[[triggers]]
name = "fauna"
words = ["fauna"]
reactions = ["👀"]
messages = ["I am listening.", "Acknowledged."]
```

| Line | What it means |
|---|---|
| `[[triggers]]` | "A new trigger starts here." Every trigger needs this line. |
| `name` | A label for you. It shows up in the error log if something goes wrong. Members never see it. |
| `words` | The words that set it off. One or more, each in double quotes, separated by commas. |
| `reactions` | Emoji Fauna can add to the message. Can be empty: `[]`. |
| `messages` | Replies Fauna can post in the channel. Can be empty: `[]`. |

Every block needs all four lines (`name`, `words`, `reactions`, `messages`), at least one word, and at
least one reaction **or** one message.

Lists always use square brackets, with each item in double quotes and commas between them:
`["one"]`, `["one", "two", "three"]`, or `[]` for an empty list.

## 3. How Fauna uses them

- **Capitals don't matter.** `fauna`, `Fauna` and `FAUNA` all match.
- **Words also match inside longer words.** `fauna` matches "Faunas" and "faunatastic". Pick words that
  won't turn up by accident inside common words (`rat` would match "rather" and "great").
- **Every matching trigger fires**, once per message. If a message contains words from three triggers, each
  of the three picks its own response:
  - all the reactions picked are added (Discord allows at most 20 different emoji on one message; any
    beyond that are skipped);
  - **at most one text reply** is posted. If several triggers pick a reply, only the one highest in the
    file is posted, so put the replies you care about most higher up.
- **You choose reaction or reply by which list you fill in:**
  - only `reactions` filled (`messages = []`): she always reacts;
  - only `messages` filled (`reactions = []`): she always replies;
  - both filled: she picks one from all of them, each with an equal chance. With one reaction and two
    messages, she reacts one time in three and replies two times in three.
  Within a list, every item has an equal chance.
- **Replies have a cooldown per channel**: after Fauna posts a reply in a channel, she posts no other
  trigger reply there for 15 seconds (`trigger_text` in the `[cooldowns]` section). If a reply is picked
  during the cooldown, she does nothing that time. Reactions have no cooldown.
- **Bots are ignored**, including Fauna herself.
- Fauna reads the message to check it, but saves nothing from it.

## 4. Common tasks

### Add a reply to an existing trigger

Find its block and add your text to `messages`:

```toml
messages = ["I am listening."]
```

### Add a new trigger

Copy an existing block, paste it at the end of the file, and change it:

```toml
[[triggers]]
name = "good morning"
words = ["good morning", "gm"]
reactions = ["☀️"]
messages = ["Good morning. Systems nominal."]
```

(Careful with very short words like `gm`: they match inside other words, such as "pigment".)

### Remove a trigger

Delete its whole block, from its `[[triggers]]` line down to its `messages` line. Or, to keep it for
later, put `#` at the start of each of its lines.

### Turn all triggers off for a while

No file editing needed: a moderator can type `/faunatoggle triggers off` (and `on` again later).

## 5. Writing emoji

- **A normal emoji:** paste it as itself, in quotes: `"👀"`, `"☀️"`.
- **A server (custom) emoji:** write it as `"<:name:ID>"`, for example `"<:ICLOGO:1526856504924307567>"`.
  To find it, type a backslash and the emoji in any Discord channel, like `\:ICLOGO:`, and send it.
  Discord shows the full `<:name:ID>` text instead of the picture. Copy that.
- An **animated** server emoji starts with `<a:` instead of `<:`. The backslash trick shows that too.
- A server emoji only works if it belongs to a server Fauna is in. Otherwise the reaction fails, and
  the error log records it.

## 6. Writing replies

- Keep replies short and in Fauna's voice: calm, gentle, a little mechanical.
- A reply can't contain a plain double quote, because quotes mark where the text starts and ends. Either
  write `\"` for each quote inside it, or wrap the whole reply in single quotes instead:

  ```toml
  messages = ["She said \"hello\".", 'She said "hello".']
  ```

- Pinging: put `{user}` in a reply and Fauna replaces it with a mention of the person who wrote the
  message, which pings that one person, for example `messages = ["Acknowledged, {user}."]`. Nothing
  else in a reply can ping: @everyone, roles and other member mentions are always blocked.

## 7. Making changes take effect

Pull the change (or save your copy, if you are only trying it out), then **restart Fauna**: stop her with Ctrl+C in her window, and start her again
with `uv run python -m fauna`. Fauna reads the file only when she starts.

If a block is wrong, Fauna does not start. She prints what is wrong in plain words, for example
`trigger 3 (good morning) needs at least one word in words.` Fix that line and start her again.

## 8. If something goes wrong

| What you see | Likely cause |
|---|---|
| Fauna won't start and mentions a trigger | A line in that block is missing or empty. Compare it with the examples above. |
| Fauna won't start, and the error mentions a line number but not a trigger | A typing slip: a missing quote, bracket or comma. Check the line it names. |
| A server emoji never appears | The emoji is from a server Fauna is not in, or the name or ID is wrong. Check `logs/errors.log`. |
| A trigger never fires | Its words are not in the message exactly as written in the file, or triggers are switched off (`/faunastatus` shows it). |
| A reply doesn't appear | Another trigger higher in the file posted its reply instead, a reply was already posted in that channel in the last 15 seconds, or she picked one of that trigger's reactions this time. |
| A trigger fires when it shouldn't | One of its words appears inside other common words. Use a longer word. |

## 9. Emojis for MATs

Reactions to MATs (RAT, DW and so on) are not in `config.toml`. They have a file of their own,
`data/mat_emojis.csv`, with one line per MAT:

```
triggers,emoji
RAT; rations,<:rat:123456789012345678>
```

(That emoji code is made up. Section 5 shows how to find a real one.)

- Before the comma: the ticker and any common names, separated by semicolons. After it: the emoji.
- **These match differently from word triggers.** The word has to stand on its own: "500 rat", "500rat" and
  "RAT.IC1" match, but "great" and "rats" do not. If "ration" and "rations" should both count, list both.
- Some tickers are everyday words, such as SUN or WIN. For those, list only the common name.
- At most 5 MAT emojis are added to one message, in the order the MATs appear in it.
- A line without an emoji does nothing yet. A line with a mistake is skipped, and `logs/errors.log` says which
  line and why. The other lines keep working.
- Each server's emojis have their own IDs, so ICON needs other codes than the test server.
- Edit the file on GitHub or in Notepad. A change needs a restart. To switch all of it off for a while, use
  `/faunatoggle ticker-emojis off`.
