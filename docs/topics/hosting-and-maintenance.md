# Hosting, deployment and maintenance

_Derived from `docs/DESIGN_DOC.md`, last updated 2026-12-02. The design doc holds the full detail; section numbers are given as "s3" and so on._

## Where Fauna runs (s10)
- Built and tested in Claude Code in the cloud (a Linux sandbox started from the GitHub repo). The sandbox
  runs her only while a session is open and may not reach Discord or the price source; if not, test
  elsewhere, such as Tartarus's PC.
- Test location: a separate test server with a separate test bot (its own token); IDs are swapped in the
  config file.
- Live: server space offered by a friend, meant to be up 24/7. Still open: its operating system, how
  Tartarus logs in, how the bot restarts (deployment steps to be written then).
- Slash commands: guild-scoped while testing, global when ready.
- Rollback through GitHub (private repo, account TartarusMkII-IMP).
- Only ever run one copy per token (s17).

## Health and support (s14)
- No outside monitoring. Tartarus checks that Fauna shows as online; the host's process manager should
  restart her after a crash (to settle with the friend's server).
- No metrics. Players report problems and requests to Tartarus directly.

## Maintenance (s14, s17)
- Dependency versions are pinned. Every few months, or when something breaks, upgrade one library at a
  time, run the tests, then run the full live checklist.
- If maintenance stops: shut Fauna down and tell members.
