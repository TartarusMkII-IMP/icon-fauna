# First run on your PC (December 12)

This guide takes you from a fresh Windows PC to Fauna running in the test server. Do the steps in
order. Each one says what you should see. If something looks different, stop and tell Claude what you
saw (you can paste the error text; it never contains the token).

Time needed: about 30 to 45 minutes the first time.

## 1. Install the tools (once)

1. **uv.** This tool sets up Python and the packages Fauna needs. Open **PowerShell** (Start menu > type
   PowerShell) and run:

   `winget install --id=astral-sh.uv -e`

   Then **close PowerShell and open it again**, so Windows can find the new command.
   Check: `uv --version` should print `uv` and a number.
   You do not need to install Python yourself. Fauna needs Python 3.12 or newer; uv uses the one on your
   PC if it is new enough, and downloads one if not.
2. **GitHub Desktop.** Install it from desktop.github.com and sign in with your GitHub account
   (TartarusMkII-IMP). This is the easiest way to download the private repository and get updates later.

## 2. Get the code (once)

1. In GitHub Desktop: **File > Clone repository**, pick `icon-fauna`, and note the folder it uses
   (for example `Documents\GitHub\icon-fauna`). Click Clone.
2. Later, to get Claude's newest changes: open GitHub Desktop, make sure the branch is `main`, and
   click **Fetch origin**, then **Pull origin**.

## 3. Set up Python for Fauna (once)

In PowerShell, go to the project folder and set it up (change the path if yours differs):

```
cd $HOME\Documents\GitHub\icon-fauna
uv sync
```

`uv sync` makes a private Python folder for Fauna (`.venv`) and installs the exact package versions listed
in `uv.lock`.

- You do not need to activate anything. Commands that start with `uv run` use Fauna's private Python by
  themselves. In a new PowerShell window, you only need the `cd` line first.
- **Set up before uv was used?** Do the uv install in step 1, then run the two lines above. Your price data
  and saved switches are not touched.
- Check: `uv run python -m pytest` should end with every test passed and none failed (for example
  `176 passed`; the number grows as tests are added).

## 4. Make your two private files (once)

**Is Fauna already on this PC, from before `token.toml` existed?** Then do section 8 first.

```
Copy-Item server.test.toml server.toml
Copy-Item token.example.toml token.toml
notepad token.toml
```

- `server.toml` says which server Fauna runs in. This copy is for the test server.
- In `token.toml`, replace `PASTE_TOKEN_HERE` with the **test bot's** token (Discord developer portal > your
  test application > Bot > Reset Token). Keep the quotes around it. Save and close.
- These two files are never uploaded to GitHub. Never paste the token into a chat or into another file.
- All other settings and Fauna's wording are in `config.toml`, which **is** on GitHub. Change it there and
  pull. If you only want to try something on this PC, change it here and undo it afterwards: in GitHub Desktop,
  open the **Changes** tab, right-click `config.toml` and pick **Discard changes**. Otherwise the next update
  may refuse to come in.
- If the IDs in `server.test.toml` ever change, copy it to `server.toml` again.
- **To run in ICON instead:** copy `server.icon.toml` to `server.toml`, put the live bot's token in
  `token.toml`, and restart.

## 5. Check the bot's set-up in Discord (once)

1. **Intents.** Developer portal > test application > **Bot**: "Server Members Intent" and "Message
   Content Intent" are both switched on. (Already done, but worth a glance.)
2. **Invite the bot to the test server.** Developer portal > test application > **General
   Information** > copy the **Application ID** (not secret). Put it into this address in place of
   `APPLICATION_ID` and open it in your browser:

   `https://discord.com/oauth2/authorize?client_id=APPLICATION_ID&scope=bot+applications.commands&permissions=248896`

   Pick the test server and authorize. `248896` is exactly the permissions Fauna needs: View
   Channels, Send Messages, Embed Links, Attach Files (for the `/mat` picture), Read Message History, Add
   Reactions, Mention Everyone.
   (If the bot is already in the server but was invited without `applications.commands`, open the
   link again anyway; it adds the missing part.)
3. **Admin channel.** Make sure Fauna can post in the alerts channel (give her the moderator role or
   a role allowed to post there).
4. **Reports channel.** Fauna also needs to see and post in the private reports channel. Give her View
   Channel, Send Messages, Embed Links and Mention Everyone there.
5. **Your moderator role.** For the moderator tests you need the role with ID
   `1579104065642569829`. For the "non-moderator" tests, use a second person, or temporarily
   remove the role from yourself.

## 6. Start Fauna (every time)

In PowerShell:

```
cd $HOME\Documents\GitHub\icon-fauna
uv run python -m fauna
```

You should see, within a few seconds:

```
Item names loaded: 370 items.
MAT emojis loaded: 0. Still without an emoji: 5.
At start-up, before downloading: Price data status: failed (no price data downloaded yet)
Connecting to Discord. Prices are downloaded now, then every 6 hours. Press Ctrl+C to stop.
[... UTC] Price pull done. Price data status: healthy (2214 entries, newest from ...)
Fauna is online as Fauna#....
```

(The first "failed" line is normal on the very first run: there is no price copy yet.)

- Stop her with **Ctrl+C**. To start her again, run the last line again. Only ever run **one** copy per token.
- If she prints "Fauna cannot start" or "could not ...", the message says what to fix.
- Errors are also written to `logs\errors.log`.

## 7. Run the live checks

Open `docs/MANUAL_TESTS.md` and work through B1 to B30 with Claude. Things to know:

- **B10 and B11** need someone else to join the test server (and a bot to be added).
- **B17** (stale data): set `stale_after_days = 0.0001` in `config.toml`, restart, then put it back
  to `2` and restart again. Discard your changes to `config.toml` at the end (see section 4).
- **B18** (failed pull): change `source_url` to a broken address, restart, then put it back.
- **B28**: the ICLOGO emoji lives in the ICON server. If Fauna is not in that server, the reaction
  will fail in the test server; that is expected, and the error log should name the trigger and the
  emoji. It is also the moment to confirm the emoji's name really is `ICLOGO`.

## 8. Updating a PC where `config.toml` still holds the token (once)

Before Fauna 1.4, `config.toml` was your own private file with the token in it. Now it is a normal file on
GitHub. **The update replaces your old `config.toml` without any warning,** so keep a copy first. In this order:

1. **Before you pull,** copy your `config.toml` to a folder outside the project, for example your desktop:

   `Copy-Item config.toml $HOME\Desktop\old-config.toml`

   Check that the copy is really there. (If your desktop is in OneDrive, use another folder: the copy holds the
   token, and OneDrive would upload it.)
2. Pull the update in GitHub Desktop (Fetch origin, then Pull origin).
3. Make the two private files as in section 4. The token is in `old-config.toml`, on the line `token = "..."`.
4. Did you change any wording or settings in your old file? Put those changes in the new `config.toml` on
   GitHub (or ask Claude to), but **never the token or the line it is on.**
5. Start Fauna (section 6). Once she is online, delete `old-config.toml` and empty the Recycle Bin, because it
   still holds the token.
