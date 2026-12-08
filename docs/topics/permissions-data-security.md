# Permissions, stored data and security

_Derived from `docs/DESIGN_DOC.md`, last updated 2026-12-02. The design doc holds the full detail; section numbers are given as "s3" and so on._

## Discord permissions and intents (s4)
- Permissions: View Channel, Send Messages, Embed Links, Mention Everyone, Read Message History,
  Add Reactions. Never Administrator.
- Needs to post in #welcome-mat and #admin-discussion-public (only moderators can post there, so Fauna
  gets the moderator role or a custom role; a reminder is in the config file). A custom role with only
  what she needs is preferred (s17).
- OAuth2 scopes: `bot` and `applications.commands`.
- Privileged intents: Server Members (for the welcome) and Message Content (for triggers).
- No DMs, ever. Server channels only.
- Fauna doesn't manage roles or nicknames.

## Data (s5)
- Stored: the price copy of all.json, an error log, the data status flag, each feature's on/off state.
- Not stored, on purpose: any per-user data, message content, command history. The name of whoever
  triggered a welcome or command is discarded after the response.
- Nothing per-user, so no deletion or export is needed.

## Security (s11)
- The bot token is a placeholder Tartarus fills in by hand on deployment. Never in code, on GitHub, or
  in chats. The test bot and live Fauna each have their own token.
- If the token leaks, reset it in the developer portal (s17).
- Logs never contain the token or member information.
- Access to the developer portal, the repo and the host: Tartarus only.
- No third-party API keys.

## Policy (s12)
- Follow Discord's Developer Terms and Developer Policy. No DMs, so the rule on contacting users without
  permission doesn't apply.
- refined-prices: permission from razenpok assumed, and credited (s16). Still open: ask razenpok to confirm.
