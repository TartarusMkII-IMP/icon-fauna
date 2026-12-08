# /mat and price data

_Derived from `docs/DESIGN_DOC.md`, last updated 2026-12-02. The design doc holds the full detail; section numbers are given as "s3" and so on._

## /mat command (s3, s7)
- `/mat <ticker> [market]`, same name as the in-game command. Market defaults to IC1 (e.g. `/mat rat`,
  `/mat rat nc1`). Works in every channel where users can post, for everyone.
- Public reply, as an embed (room for images later).
- Shows: full item name, 7-day VWAP on the chosen market, 7-day volume, estimated daily volume
  (7-day volume / 7), and a target production of 10% of the daily volume.
  Fields in all.json: `VWAP7D`, `Traded7D`, `AverageTraded7D`.
- No trades in 7 days (empty or zero values): shows "No trades in 7d".
- Stale data (over 2 days old): the reply adds a warning.
- Footer: as built, "Data updated via refined-prices" followed by Discord's timestamp, shown in each
  reader's local time. Note: the design doc (s3, s16) words it "Data updated @ [time] via refined-prices";
  Tartarus chose the built version (2026-12-08).
- Errors: unknown ticker gives "Unknown ticker. Please try again."; a failed lookup gives "Failed lookup"
  plus which piece of data is missing.
- Cooldown: 20 seconds per person; too soon gets an ephemeral reply (s3, s8).

## Price source (s3, s5)
- **Only** refined-prices `all.json` (refined-prun.github.io/refined-prices). Never FIO.
- Our own local copy, refreshed every 6 hours by an updater job alongside the bot. /mat reads the copy.
- Keyed by FullTicker (e.g. `RAT.IC1`). Exchanges in the file: IC1, NC1, CI1, AI1, CI2, NC2.
- The file has tickers only. Full names come from `data/materials.csv` (four columns: ticker,
  fio_name, readable_name, category; matched on ticker; a missing ticker shows as the bare ticker).
  See the materials.csv decision in s16.
- No key, no cost; about 1.4 MB per pull, 4 pulls a day.

## Health status and alerts (s14)
- After each pull a status flag is set: healthy, stale (timestamps over 2 days old), or download failed.
- Every failed pull alerts admins in #admin-discussion-public. A moderator can turn the data pull off
  to stop the alerts.
- One notice when the data first goes stale, and one when it is current again.
- If the feed fails, we wait for refined-prices to return. Falling back to FIO would need a redesign (s17).
