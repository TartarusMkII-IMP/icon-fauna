# Ideas for later

Ideas that are not part of the current build. Each says where it came from.

## `{user}` in trigger replies (2026-12-12)

Let a trigger reply name the person who wrote the message, e.g. `Acknowledged, {user}.`

What it would take: Fauna fills `{user}` with a mention of the message's author; that reply may ping
only that one person (everyone else stays blocked); a test for both; and a section in
`docs/TRIGGERS_GUIDE.md`. About 20 lines of code plus tests. Nothing would be stored.
