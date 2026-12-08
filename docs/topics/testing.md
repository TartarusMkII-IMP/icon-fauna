# Testing

_Derived from `docs/DESIGN_DOC.md`, last updated 2026-12-02. The design doc holds the full detail; section numbers are given as "s3" and so on._

## Two kinds of tests (s13, s16 open question 1)
- **Automated tests** (Claude Code runs them): `python -m pytest`. The design doc asks for a small set
  covering the data logic (reading all.json, empty values, the 10% math, the stale check).
- **Live checks** (Tartarus runs them): in the test server with the test bot, on his own PC. Claude Code
  explains each step in plain language; Tartarus checks the behavior instead of reading the code line
  by line.

## Where the checklists are
- `docs/MANUAL_TESTS.md`: the live checklist (B1 to B30). It follows the full test checklist in s13.
- `docs/FIRST_RUN.md`: setting up a fresh PC and starting the bot for the first time.

## Test server notes (s13)
- Has a role standing in for @moderator, so moderator commands can be tried.
- Welcome test: someone else joins (no spare account). No trial period in ICON afterwards.
