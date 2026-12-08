# Architecture and the config file

_Derived from `docs/DESIGN_DOC.md`, last updated 2026-12-02. The design doc holds the full detail; section numbers are given as "s3" and so on._

## Stack and structure (s6)
- Python, written by Claude Code, with comments on each section explaining its purpose so Tartarus can
  learn from the code (s6, s16).
- Each feature is its own module, so features can be added or removed without reworking the rest.
- Processes: the bot plus an updater job that refreshes the price copy every 6 hours. One server, no
  sharding.

## Config file (s6, s9, s16)
- One config file, easy to find and edit by hand, holds all settings: channel and role IDs, cooldowns,
  pull interval, stale threshold, default market.
- Fauna's phrases and message texts each live in their own clearly labeled section. The credits text
  has its own labeled spot.
- The bot token is a placeholder filled in by hand on deployment (see `permissions-data-security.md`).
- The trigger list lives here too (see `welcome-and-triggers.md`).

## Logging (s14, s16)
- Errors only, in their own file, kept forever (no rotation).
- Never the token or member information.

## Changelog (s9)
- Kept for our own use and packaged with the system. Fauna doesn't show it.
