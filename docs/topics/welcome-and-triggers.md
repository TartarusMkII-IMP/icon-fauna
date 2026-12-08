# Welcome post and word triggers

_Derived from `docs/DESIGN_DOC.md`, last updated 2026-12-02. The design doc holds the full detail; section numbers are given as "s3" and so on._

## Welcome post (s3, s8)
- On member join: a post in #welcome-mat that @mentions the new member. No DM.
- Points to #rules (by link) and mentions the nickname format, with no enforcement. It also says the
  nickname can be changed with /nick. The full text is quoted in s3; the live wording is in the config
  file's welcome section.
- Nickname format, as the bot uses it: "[CLAN] User Name | company code", example
  "[ICON] TartarusMkII | IMP". The design doc also writes it as "(CORP) (Usr Name) | (Company)" in the
  quoted post; which is right is still open, so ask Tartarus before changing it.
- Bots that join are ignored. A member who leaves and rejoins gets a new welcome: no list of
  welcomed users is kept.
- Can be switched off by a moderator toggle.

## Word triggers (s3, s16)
- Fauna reads messages; when one contains a trigger word or phrase from the list in the config file,
  she responds with an emoji reaction or a posted message (server emojis allowed), picked at random
  from that trigger's responses.
- Each message fires only the **first** matching trigger in the list.
- Examples: "Fauna" gets the eyes emoji reaction. "Insitor" gets the ICON server emoji as a **reaction**
  (as built; Tartarus chose this on 2026-12-08. The design doc, s3, says the emoji is posted).
- Ignores all bots, including herself.
- Text responses have a per-channel cooldown set in the config file (starting at 15 seconds).
  Reactions have none.
- Adding a trigger means adding an entry to the list in the config file.
- She reads message text but stores none of it (s4).
