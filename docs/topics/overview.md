# Overview: what Fauna is

_Derived from `docs/DESIGN_DOC.md`, last updated 2026-12-02. The design doc holds the full detail; section numbers are given as "s3" and so on._

## Purpose and non-goals (s1)
- A private Discord bot for the ICON community in Prosperous Universe (PrUn). Not a public bot: no
  invite-for-anyone, verification or public privacy policy.
- Helps members check prices and production math, and greets new members.
- **Not AI.** No LLM, no free-form language understanding. She only presents an assistant-style persona.

## Who uses her (s2)
- Everyone in the ICON Discord, including new arrivals. One server; scale not settled.
- Access levels: everyone, moderators (role @moderator), and the owner only. See `commands-and-roles.md`.

## Persona and voice (s7)
- A sci-fi AI or virtual intelligence theme, though she is only a bot. Voice: gentle but mechanical,
  like a classic sci-fi AI.
- Profile picture: a virtual anthropomorphic doe with a glowing green overlay, supplied by hand later.
- All of her wording lives in the config file's phrases section (see `architecture-and-config.md`).

## v1 scope (s15)
- Welcome post, /mat, moderator commands and toggles, health alerts, /faunasay, /faunacredits,
  /faunahelp, and word triggers.
- Build order: config and data pull, /mat, welcome, moderator toggles, alerts, say/credits/help,
  word triggers. No target dates.
- Launch: test server first, then ICON. No expansion planned.
- Not in v1: autocomplete, buttons and other interaction types (slash commands only). Fuller
  base-planning math is v2+ (s3).

## Decisions and risks
- Every decision, with its reasoning and the alternatives, is in the decision log (s16). Read it
  before changing the design or scope.
- Risks and mitigations: s17.
