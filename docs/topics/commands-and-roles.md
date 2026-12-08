# Commands and who can use them

_Derived from `docs/DESIGN_DOC.md`, last updated 2026-12-02. The design doc holds the full detail; section numbers are given as "s3" and so on._

All commands are slash commands with lowercase names (s3).

| Command | Who | What it does |
| --- | --- | --- |
| /mat | Everyone | Price lookup, see `mat-and-price-data.md` |
| /faunacredits | Everyone | Prints the credits text from the config file |
| /faunahelp | Everyone | Ephemeral command list (details below) |
| Feature toggles | Moderators | Switch each feature on or off |
| Data-age check | Moderators | Shows how old the price data is |
| Forced data pull | Moderators | Pulls refined-prices now; 20-second cooldown |
| /faunasay | Owner only | Posts text as Fauna in a chosen channel |

## Roles (s2, s4, s9)
- Moderators: role @moderator (ICON ID 1524648130656731268). Non-moderators are refused.
- Owner: Tartarus, user ID 87596565149028352, checked on every use of /faunasay.
- The test server uses its own IDs, swapped in the config file (s10).

## Details
- **/faunasay [channel] [text]** (s3): channel chosen with Discord's picker. Mentions work as typed,
  including @everyone, if Fauna has Mention Everyone. No extra checks and no handling for a failed post,
  by choice (s16, s17).
- **/faunahelp** (s3): everyone gets a first ephemeral message listing the public commands, each with a
  one-line description and an example. Moderators also get a second, separate ephemeral message with the
  public and moderator commands; it does not replace the first. /faunasay is listed only for the owner.
- **/faunacredits**: text pre-written in its own labeled spot in the config file; credits razenpok
  for refined-prices (s16).
- **Toggles** (s9): every feature has a moderator-only toggle. Everything else (IDs, phrases) is
  edited by hand in the config file.
- Admin and testing commands are moderator-only (s9).
