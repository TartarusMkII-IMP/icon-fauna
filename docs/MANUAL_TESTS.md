# Fauna manual tests (Part B)

These checks need the bot connected to Discord, so Tartarus runs them on his own PC with the **test bot's**
token against the **test server**. Claude Code in the cloud cannot do them. Claude Code on his PC can help, for
example by starting Fauna in the test server if he says yes first (see the hard rules in `CLAUDE.md`). Claude
Code tells Tartarus which items are ready at the end of each build step; Tartarus reports the result (pass,
fail, or what he saw; the error log can be pasted, because it never contains the token).

For the first time on a new PC, follow `docs/FIRST_RUN.md` step by step instead.

How to run the bot on the PC (PowerShell, from the repo folder, after pulling the branch):
`uv sync`,
copy `server.test.toml` to `server.toml` and `token.example.toml` to `token.toml`, paste the test bot token into
`token.toml`, then `uv run python -m fauna`. Only one copy of the bot may run per token. Stop it (Ctrl+C) before running another.

Some tests ask you to change `config.toml`. That file is on GitHub, so undo your changes when you are done: in
GitHub Desktop, **Changes** tab, right-click `config.toml`, **Discard changes**.

Mark each item when done: [ ] not yet, [x] passed, [!] failed (describe).

## After step 1: config and data pull
- [ ] B1. Start the bot: it downloads the price file and prints the status flag `healthy`.
- [ ] B2. Look at `data/prices.json`: it exists and is about 1.4 MB.
- [ ] B3. Fauna shows as online in the test server's member list.

## After step 2: `/mat`
- [ ] B4. `/mat rat` (no market given, so IC1 is used): the picture shows the full name, 7-day average
  price, 7-day volume, estimated daily volume and the 10% target (since 1.3: see E20), with the footer "Data updated via refined-prices • [time]", where the time is shown in
  your own local time (Discord converts it for each reader).
- [ ] B5. `/mat rat nc1` (another market) works, and the market dropdown offers all six codes.
- [ ] B6. `/mat` with a made-up ticker: "Unknown ticker. Please try again."
- [ ] B7. `/mat` for an item with no trades in 7 days: "No trades in 7d" on the plain card, without a picture.
- [ ] B8. Run `/mat` twice within 20 seconds: the second gets an ephemeral cooldown reply (only you see it).
- [ ] B9. The reply is public (others can see the embed) and the embed looks good on a phone.

## After step 3: welcome post
- [ ] B10. Have someone else join the test server: the welcome post appears in the welcome channel with an
  @mention of them and a working link to the rules channel.
- [ ] B11. Add a bot to the test server: Fauna ignores it.
- [ ] B12. The joining person receives no DM from Fauna.

## After step 4: moderator commands and toggles
- [ ] B13. As a moderator: the data-age check, the forced data pull and each feature toggle work.
- [ ] B14. As a non-moderator: the forced data pull and the toggles are refused. (Since 1.1 the data-age check, `/faunastatus`, is open to everyone: see C7.)
- [ ] B15. Toggle the welcome off, have someone join (nothing is posted), then toggle it back on.
- [ ] B16. Restart the bot: the toggles and the data status are remembered.

## After step 5: health alerts
- [ ] B17. Simulate stale data (lower the stale threshold in `config.toml`): `/mat` adds the stale
  warning and one admin notice is posted; restore it and one recovery notice is posted.
- [ ] B18. Simulate a failed pull (break the source address in `config.toml`): an admin alert is posted
  for every failed pull; restore it.
- [ ] B19. Restart while data is stale: the stale notice is not posted again.

## After step 6: `/faunasay`, `/faunacredits`, `/faunahelp`
- [ ] B20. `/faunasay` works for Tartarus and posts the text in the chosen channel as Fauna.
- [ ] B21. `/faunasay` is refused for anyone else.
- [ ] B22. `/faunacredits` prints the credits text from the config file; change the text, restart, and check
  it updates.
- [ ] B23. `/faunahelp` as a regular member: one ephemeral message with the public commands only.
- [ ] B24. `/faunahelp` as a moderator: two separate ephemeral messages (the second does not replace the
  first); `/faunasay` is listed only for Tartarus.

## After step 7: word triggers
- [ ] B25. A message with a trigger word gets its reaction or response ("Fauna" gets the eyes emoji).
- [ ] B26. A message with two triggers sets off both (since 1.2: see D4 and D5); bots are ignored.
- [ ] B27. A second text response in the same channel within the cooldown is skipped while reactions still
  work; changing the cooldown value in `config.toml` takes effect after a restart.
- [ ] B28. The "Insitor" emoji reaction (check the emoji really is named `ICLOGO`): it appears, or (if the emoji is not available in the test server)
  the error log shows an entry with the trigger name, the emoji ID and Discord's error, and the bot keeps
  running.

## Final pass (step 8)
- [ ] B29. Run every item above once more in one sitting.
- [ ] B30. The error log has entries for the failures you caused, and no token or member information.

## Fauna 1.1

Run these together with B1 to B30, with the test bot in the test server. Edit `config.toml` on your
PC and restart Fauna after each edit.

### Word triggers (step 1)
- [ ] C1. Following `docs/TRIGGERS_GUIDE.md`, add a text reply to the `fauna` trigger, for example
  `messages = ["I am listening."]` (keep `reactions = ["👀"]`). Restart, then say "fauna" several times in
  one channel. You should see: sometimes the 👀 reaction, sometimes the reply, and never two replies
  within 15 seconds in that channel (a reply picked too soon is simply skipped).
- [ ] C1b. Change the reply to `messages = ["Acknowledged, {user}. @everyone"]`, restart, and say "fauna"
  until she replies. You should see: the reply shows your name as a mention and you get a ping; the
  `@everyone` shows as plain text and pings nobody (ask someone else in the server, or check that no
  one else got a notification).

### `/mat` autocomplete (step 2)
- [ ] C2. Type `/mat` and then `ra` slowly in the ticker box. You should see: a list of suggestions
  such as `RAD - Radio Device` and `RAT - Basic Rations` appears after the first letter and gets shorter
  as you type more. An empty box shows no suggestions.
- [ ] C3. Pick `RAT - Basic Rations` from the list and send. You should see: the normal `/mat` picture for
  Basic Rations, `RAT.IC1`.
- [ ] C4. Ignore the suggestions: type `rat nc1` the old way (ticker `rat`, market NC1) and send. You
  should see: the normal card for NC1. A made-up ticker such as `zzz` still gets
  `Unknown ticker. Please try again.`
- [ ] C5. Search by name: type `rations` in the ticker box. You should see: `RAT - Basic Rations` among
  the suggestions.
- [ ] C6. On a phone, do C2 again. You should see: the suggestions are readable and can be tapped.

### `/faunastatus` for everyone (step 3)
- [ ] C7. As a regular member (no moderator role), run `/faunastatus`. You should see: the same report a
  moderator gets (price data status, newest data, last pull, features), marked "Only you can see this".
- [ ] C8. As a regular member, run `/faunapull` and `/faunatoggle`. You should see:
  `Sorry, this command is for moderators only.` for both, only you can see it, and nothing changes.
- [ ] C9. As a regular member, run `/faunahelp`. You should see: `/faunastatus` in the public
  `Commands` list, between `/mat` and `/faunacredits`.
- [ ] C10. Run `/faunastatus` twice within 20 seconds. You should see: the second reply is
  `Please wait N more seconds before using /faunastatus again.`, only you can see it. Someone else can
  still use it straight away.

## Fauna 1.2

Run these with the test bot in the test server.

### Private `/mat` error messages (step 1)
- [ ] D1. Run `/mat` with a made-up ticker such as `zzz`. You should see: `Unknown ticker. Please try
  again.`, marked "Only you can see this".
- [ ] D2. Wait 20 seconds, then run `/mat cmk`. You should see: `Failed lookup: no entry for CMK.IC1.`,
  again only visible to you.
- [ ] D3. Wait 20 seconds, then run `/mat rat`. You should see: the normal price picture, without "Only you can
  see this", so everyone in the channel sees it.

### Several triggers per message (step 2)
- [ ] D4. In `config.toml`, add this test trigger at the end of the file and restart:

  ```toml
  [[triggers]]
  name = "test"
  words = ["testing"]
  reactions = ["✅"]
  messages = []
  ```

  Then say "fauna testing". You should see: both 👀 and ✅ on your message.
- [ ] D5. Change the test trigger to `reactions = []` and `messages = ["Test reply."]`, and add a second one
  with `name = "test 2"`, the same `words`, `reactions = []` and `messages = ["Second reply."]` below it.
  Restart and say "fauna testing". You should see: 👀 on your message and the reply `Test reply.`, never
  `Second reply.` Say it again within 15 seconds: 👀 again, but no reply. Remove both test triggers afterwards.

### Startup and shutdown messages (step 3)
Watch the admin channel for these.
- [ ] D6. Start Fauna. You should see: one post, `I am online. All systems are ready.`
- [ ] D7. Stop her with Ctrl+C. You should see: `I am shutting down. Goodbye for now.`
- [ ] D8. Start her, wait for the online post, then close her window with the X. Start her again. You should
  see: `I am online again. My last shutdown was unexpected.` (Usually there is no goodbye when the window
  is closed this way.)
- [ ] D9. Stop her with Ctrl+C and start her once more. You should see: the goodbye, then the normal
  `I am online. All systems are ready.`

Only once she runs on the live server (it can't be tested on Windows):
- [ ] D10. Stop or restart her the normal way for that server. You should see: the goodbye, and then the
  normal online message, not the "unexpected" one.

## Fauna 1.3

Run these with the test bot in the test server. **Before you start:**

1. In PowerShell, run `uv sync` once. It installs the new package that draws the `/mat` picture.
2. In the test server, give Fauna the **Attach Files** permission. In the private reports channel, give her
   **View Channel, Send Messages, Embed Links** and **Mention Everyone**.

### Archive (step 1)
- [ ] E1. As a moderator, run `/archadd`, fill in a name and a text, and send. You should see:
  `… is now in the archive.`, only visible to you. Then run `/arch` with that name, without restarting Fauna.
  You should see: Fauna posts the text, visible to everyone.
- [ ] E2. Add two or three more responses. Type `/arch` and go to the name box without typing anything. You
  should see: the names, in alphabetical order. Type a letter or two: the list gets shorter. Do the same on a
  phone: the names are readable and can be tapped.
- [ ] E3. Run `/archedit`, pick a response, and change both its name and its text. You should see: the form
  opens with the current name and text filled in, and `/arch` then knows the new name and posts the new text.
  Try to give it the name of another response: you are told the name is taken, and your text comes back in a
  second private message.
- [ ] E4. Run `/archremove` and pick a response. You should see: `… is removed from the archive.`, and the name
  is gone from the suggestions.
- [ ] E5. Run `/archlist`. You should see: all the names in alphabetical order and no word triggers, only
  visible to you.
- [ ] E6. Add a response with the text `Hello @everyone <@&1579104065642569829>` (that number is the test
  moderator role) and post it with `/arch`. You should see: the text appears, and nobody gets a notification.
- [ ] E7. As a regular member, run `/archadd`, `/archedit` and `/archremove`. You should see:
  `Sorry, this command is for moderators and Archive editors only.` each time, and no form.
- [ ] E8. Run `/arch` twice within 20 seconds. You should see: the second time,
  `Please wait N more seconds before using /arch again.`, only visible to you.
- [ ] E9. Run `/faunatoggle archive off`, then try `/arch` and `/archadd`. You should see:
  `This function is currently disabled.` and no suggestions. Switch it on again: your responses are still there.
- [ ] E10. Stop Fauna with Ctrl+C and start her again. You should see: `/archlist` still shows every response.

### Private reports (step 2)
Send these as a regular member who cannot see the reports channel, and have a moderator watch that channel.
- [ ] E11. Run `/report`, write something and send. You should see: a form that says moderators will see who
  sent it, then `Report delivered to the moderators.`, only visible to you. In the reports channel: a ping of
  the moderator role and a card with your text, your name, the channel and the time. Nothing shows up in the
  channel you sent it from.
- [ ] E12. Wait a minute, then right-click someone's message > **Apps** > **Report to moderators**, and send.
  You should see: the report arrives with a second card that has a copy of the message, who wrote it, when,
  and a link that opens it.
- [ ] E13. Do E11 and E12 on a phone (press and hold the message instead of right-clicking).
- [ ] E14. Delete the message you reported in E12. You should see: the copy in the reports channel can still
  be read.
- [ ] E15. Write a message containing `@everyone`, then report it with a report that also contains `@everyone`.
  You should see: only the moderators are notified by the report.
- [ ] E16. Send a report, then try both ways again within a minute. You should see:
  `Please wait N more seconds before sending another report.`, and no form.
- [ ] E17. Take away Fauna's permission to post in the reports channel, wait a minute, and send a report. You
  should see: `I could not deliver your report. Please contact a moderator another way.`, then your text in a
  second private message. You can try again straight away. The error log names the channel, but not you or your
  text. Give the permission back.
- [ ] E18. Run `/faunatoggle report off` as a moderator, then try both ways. You should see:
  `This function is currently disabled.` Switch it on again: both ways work.
- [ ] E19. In `server.toml`, give `reports` the same ID as `admin` and start Fauna. You should see: she does not
  start, and explains that the two must be different channels. Put the right ID back.

### `/mat` picture (step 3)
Wait 20 seconds between `/mat` commands.
- [ ] E20. Run `/mat rat`. You should see: "thinking" for a moment, then the picture you approved, with a gold
  IC1 strip and the ear of wheat. Above it is one line of text, such as
  `RAT.IC1 | 7d avg. - 229.88 | 10% d.vol. - 8,182.41`, and below it the usual footer with your local time.
- [ ] E21. Run `/mat rat nc1` and `/mat rat ci2`. You should see: a thick cyan strip for the exchange you asked
  for, and no gold anywhere.
- [ ] E22. Look at the cards on a phone. You should see: everything can be read.
- [ ] E23. Look at a card in Discord's dark theme and its light theme (User Settings > Appearance). You should
  see: rounded corners, with no box of another colour around them.
- [ ] E24. Run `/mat rat` twice. You should see: the same numbers, but the tiles in the banner are different.
- [ ] E25. Run `/mat hcb ci1`. You should see: the picture, with `no trades` and an empty strip for some
  exchanges. Then run `/mat hcb ic1`. You should see: the plain text card with `No trades in 7d`. (Items without
  trades change from week to week. If HCB has been traded on IC1 by then, tell Claude and use another item.)
- [ ] E26. Check that the suggestions still appear while you type a ticker, and that `/mat zzz` still gives
  `Unknown ticker. Please try again.`, only visible to you.

## Fauna 1.4

Run these with the test bot in the test server.

> **Before you pull this update,** copy your `config.toml` to a folder outside the project. The update replaces
> it without any warning, and your token and any wording you changed are in it. The steps are in
> `docs/FIRST_RUN.md`, section 8.

### Separate token and server files (step 1)
- [ ] F1. Follow `docs/FIRST_RUN.md`, section 8, and start Fauna. You should see: she comes online in the test
  server as usual, and `/mat rat` works.
- [ ] F2. Stop her. Rename `token.toml` to `token2.toml` and start her. You should see: `Fauna cannot start.`, and
  that `token.toml` is missing, with how to make it. Give it its old name back, then do the same with
  `server.toml`.
- [ ] F3. With both files in place, look at the **Changes** tab in GitHub Desktop (or run `git status`). You
  should see: neither `token.toml` nor `server.toml` is listed.

### Names under Archive responses (step 2)
- [ ] F4. Add a response with `/archadd` and post it with `/arch`. You should see: the response, and under it in
  small text `Submitted by` with your server name. Nobody is pinged.
- [ ] F5. Change it with `/archedit` (someone else with the moderator role, if possible) and post it again. You
  should see: `Submitted by … · Last edited by …`.
- [ ] F6. Post a response you made before this update. You should see: no names. Edit it and post it again: only
  `Last edited by …`.
- [ ] F7. Save a response of nearly 2,000 characters and post it. You should see: the whole response, and the
  names in a second small message right below it.
- [ ] F8. Save a response that is only a link to an image, and post it. You should see: the picture still shows.
  Discord may now also show the link above it. Tell Claude if that bothers you.

### Archive editor role (step 3)
Before these: make a role in the test server, for example `Archive editor`, and give it to someone who is not a
moderator. Copy the role's ID. In your `server.toml`, remove the `#` in front of `archive_editor` and put the ID
there instead of the `0`. Restart Fauna.
- [ ] F9. As that person, use `/archadd`, `/archedit` and `/archremove`. You should see: all three work, also on a
  response a moderator made.
- [ ] F10. As that person, use `/faunapull` and `/faunatoggle`. You should see:
  `Sorry, this command is for moderators only.`
- [ ] F11. As that person, use `/faunahelp`. You should see: the normal list, and a second message
  `Archive editor commands` with only the three commands.
- [ ] F12. As someone with neither role, use `/archadd`. You should see:
  `Sorry, this command is for moderators and Archive editors only.`

### MAT emoji reactions (step 4)
Before these: upload a few emojis to the test server and put their codes in `data/mat_emojis.csv`
(`docs/TRIGGERS_GUIDE.md`, sections 5 and 9). Normal emojis such as 🐀 work too, so you can use those for some.
You need six lines with six different emojis for F16.
- [ ] F13. Start Fauna. You should see, in her window: `MAT emojis loaded:` with the number of lines you filled in.
- [ ] F14. Say `500 rat`, then `RAT.IC1`, then `500rat`. You should see: the RAT emoji on each message. Say
  `great operation, rats`. You should see: no MAT emoji.
- [ ] F15. Say `drinking water`. You should see: the DW emoji.
- [ ] F16. Say six of your tickers in one message. You should see: five emojis, for the first five, in that order.
- [ ] F17. Say `fauna, rat please`. You should see: both 👀 and the RAT emoji.
- [ ] F18. Put a mistake in one line, for example `:rat:` as the emoji, and restart. You should see: an error that
  names the line. Fauna starts anyway, and the other emojis still work. Repair the line.
- [ ] F19. Run `/faunatoggle ticker-emojis off` and say `rat`. You should see: nothing. `fauna` still gets its 👀.
  Switch it on again.

### Gold banner tiles
- [ ] F20. Run `/mat rat` and `/mat rat nc1`. You should see: green and gold tiles in the banner of both pictures,
  and no cyan ones. The ticker box, the lines and the NC1 strip are still cyan.

### Hologram light
- [ ] F21. Run `/mat rat` twice, then `/mat rat nc1`. You should see: a blue glow with beams rising from the bottom of
  every picture, in different places each time. Every number and exchange code is easy to read, also on a phone.

### Dates under Archive responses
- [ ] F22. Add a response with `/archadd` and post it with `/arch`. You should see, in small text: `Submitted by`
  with your server name, a comma, and today's date. Nobody is pinged.
- [ ] F23. Post a response you made before this update. You should see: no date. Edit it and post it again: a date
  after `Last edited by …`, and still none after `Submitted by …` (if it has that name at all).

### The `ticker-emojis` switch
- [ ] F24. Before you pull this update, run `/faunatoggle matemojis off`. Pull it, restart Fauna and run
  `/faunastatus`. You should see: `ticker-emojis off`, and no `matemojis`. Then run
  `/faunatoggle ticker-emojis on` and say a ticker that has an emoji. You should see: the emoji.

### Archive editor role, once more
- [ ] F25. Do F9 to F12 again.
