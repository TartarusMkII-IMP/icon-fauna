"""Loads the settings file (config.toml) and checks it.

Every setting Fauna needs (IDs, cooldowns, thresholds, phrases) lives in config.toml so it can be
edited by hand. This module reads that file and checks that every required setting is there and
has the right kind of value. If something is wrong, it raises a ConfigError whose message explains
the problem in plain words, so the person starting Fauna knows exactly what to fix.
"""

import tomllib
from pathlib import Path

# The six markets (exchanges) that the price data covers. These are facts about the game,
# not settings, so they live here rather than in config.toml.
EXCHANGES = ("IC1", "NC1", "CI1", "AI1", "CI2", "NC2")

# The placeholder written in config.example.toml where the real token goes.
TOKEN_PLACEHOLDER = "PASTE_TOKEN_HERE"

# Every required setting: (section, name, kind of value, short explanation).
# "id" means a Discord ID (a whole number). "number" means any number (like 6 or 0.10).
REQUIRED_SETTINGS = [
    ("discord", "token", "text", "the bot token"),
    ("discord", "guild_id", "id", "the server ID"),
    ("channels", "welcome", "id", "the welcome channel ID"),
    ("channels", "rules", "id", "the rules channel ID"),
    ("channels", "admin", "id", "the admin/alerts channel ID"),
    ("channels", "reports", "id", "the private reports channel ID"),
    ("roles", "moderator", "id", "the moderator role ID"),
    ("users", "owner", "id", "the owner's user ID"),
    ("prices", "source_url", "text", "the address the price file is downloaded from"),
    ("prices", "pull_every_hours", "number", "how often to download prices, in hours"),
    ("prices", "stale_after_days", "number", "after how many days data counts as stale"),
    ("prices", "default_market", "text", "the market /mat uses when none is given"),
    ("prices", "target_share", "number", "the target production share (0.10 means 10%)"),
    ("cooldowns", "mat", "number", "the /mat cooldown in seconds"),
    ("cooldowns", "force_pull", "number", "the forced-pull cooldown in seconds"),
    ("cooldowns", "trigger_text", "number", "the word-trigger text cooldown in seconds"),
    ("cooldowns", "status", "number", "the /faunastatus cooldown in seconds"),
    ("cooldowns", "arch", "number", "the /arch cooldown in seconds"),
    ("cooldowns", "report", "number", "the report cooldown in seconds"),
    ("phrases.welcome", "text", "text", "the welcome post text"),
    ("credits", "text", "text", "the /faunacredits text"),
]

# The /mat phrases. Each one must be present and not empty.
MAT_PHRASES = [
    "description", "ticker_description", "market_description", "title", "vwap_label",
    "volume_label", "daily_label", "target_label", "no_trades", "footer", "stale_warning",
    "unknown_ticker", "no_entry", "no_data", "cooldown", "text_line", "card_price", "card_volume",
    "card_daily", "card_target", "card_exchanges", "card_no_trades",
]
REQUIRED_SETTINGS += [
    ("phrases.mat", key, "text", f"a /mat phrase ({key})") for key in MAT_PHRASES
]

# The moderator command phrases.
ADMIN_PHRASES = [
    "pull_description", "toggle_description", "toggle_feature_description",
    "toggle_setting_description", "refused", "pull_started", "pull_finished", "pull_cooldown",
    "toggled",
]
REQUIRED_SETTINGS += [
    ("phrases.admin", key, "text", f"a moderator command phrase ({key})") for key in ADMIN_PHRASES
]

# The /faunastatus phrases.
STATUS_PHRASES = [
    "description", "status_line", "newest_line", "newest_none", "last_pull_line",
    "last_pull_none", "pull_worked", "pull_failed", "features_line", "cooldown",
]
REQUIRED_SETTINGS += [
    ("phrases.status", key, "text", f"a /faunastatus phrase ({key})") for key in STATUS_PHRASES
]

# The Archive phrases (/arch and its moderator commands).
ARCH_PHRASES = [
    "description", "name_description", "list_description", "add_description",
    "edit_description", "remove_description", "add_title", "edit_title", "name_label",
    "text_label", "added", "edited", "removed", "unknown", "name_taken", "blank", "not_saved",
    "post_failed", "list_header", "list_empty", "cooldown",
]
REQUIRED_SETTINGS += [
    ("phrases.arch", key, "text", f"an Archive phrase ({key})") for key in ARCH_PHRASES
]

# The private report phrases, including the labels on the cards.
REPORT_CARD_PHRASES = [
    "card_title", "sender_label", "channel_label", "time_label", "message_title", "author_label",
    "written_label", "link_label", "files_label",
]
REPORT_PHRASES = REPORT_CARD_PHRASES + [
    "description", "menu_name", "form_title", "form_notice", "text_label", "posted", "delivered",
    "not_delivered", "blank", "cooldown", "no_text",
]
REQUIRED_SETTINGS += [
    ("phrases.report", key, "text", f"a private report phrase ({key})") for key in REPORT_PHRASES
]
REQUIRED_SETTINGS.append(("phrases.common", "disabled", "text", "the 'feature disabled' reply"))
REQUIRED_SETTINGS += [
    ("phrases.alerts", key, "text", f"an admin alert ({key})")
    for key in ("pull_failed", "stale", "current")
]
REQUIRED_SETTINGS += [
    ("phrases.startstop", key, "text", f"a startup or shutdown message ({key})")
    for key in ("started", "started_after_unexpected", "stopping")
]
REQUIRED_SETTINGS += [
    ("phrases.say", key, "text", f"a /faunasay phrase ({key})")
    for key in ("description", "channel_description", "text_description", "posted", "refused")
]
REQUIRED_SETTINGS.append(("phrases.credits", "description", "text", "the /faunacredits description"))
REQUIRED_SETTINGS += [
    ("phrases.help", key, "text", f"a /faunahelp phrase ({key})")
    for key in ("description", "public_header", "moderator_header", "owner_header", "line",
                "example", "mat", "faunacredits", "faunahelp", "faunastatus", "faunapull",
                "faunatoggle", "faunasay", "arch", "archlist", "archadd", "archedit",
                "archremove", "report")
]

# Wording that Discord refuses when it is too long: (section, names, most characters allowed).
LENGTH_LIMITS = [
    # Command descriptions and the descriptions of their options.
    ("phrases.mat", ("description", "ticker_description", "market_description"), 100),
    ("phrases.admin", ("pull_description", "toggle_description",
                       "toggle_feature_description", "toggle_setting_description"), 100),
    ("phrases.status", ("description",), 100),
    ("phrases.say", ("description", "channel_description", "text_description"), 100),
    ("phrases.credits", ("description",), 100),
    ("phrases.help", ("description",), 100),
    ("phrases.report", ("description",), 100),
    ("phrases.arch", ("description", "name_description", "list_description", "add_description",
                      "edit_description", "remove_description"), 100),
    # Form titles and the labels of the boxes in a form.
    ("phrases.arch", ("add_title", "edit_title", "name_label", "text_label"), 45),
    ("phrases.report", ("form_title", "text_label"), 45),
    # The name of the right-click command.
    ("phrases.report", ("menu_name",), 32),
    # The titles and labels on the report cards.
    ("phrases.report", REPORT_CARD_PHRASES, 100),
]


class ConfigError(Exception):
    """Raised when config.toml is missing or has a problem. The message is meant for people."""


def _get_section(data: dict, dotted_name: str):
    """Find a section such as "phrases.welcome" inside the loaded settings.

    TOML writes nested sections with dots, so "phrases.welcome" means data["phrases"]["welcome"].
    Returns None if the section is not there.
    """
    section = data
    for part in dotted_name.split("."):
        if not isinstance(section, dict) or part not in section:
            return None
        section = section[part]
    return section if isinstance(section, dict) else None


def _kind_is_right(value, kind: str) -> bool:
    """Check that one setting holds the right kind of value.

    Note: in Python, True and False count as numbers, so we rule them out on purpose.
    """
    if isinstance(value, bool):
        return False
    if kind == "text":
        return isinstance(value, str) and value.strip() != ""
    if kind == "id":
        return isinstance(value, int) and value > 0
    if kind == "number":
        return isinstance(value, (int, float)) and value >= 0
    return False


def validate_config(data: dict) -> list[str]:
    """Check loaded settings and return a list of problems in plain words (empty means all good).

    We collect every problem instead of stopping at the first one, so they can all be fixed at once.
    """
    problems = []
    for section_name, key, kind, explanation in REQUIRED_SETTINGS:
        section = _get_section(data, section_name)
        where = f"[{section_name}] {key}"
        if section is None or key not in section:
            problems.append(f"{where} is missing ({explanation}).")
            continue
        if not _kind_is_right(section[key], kind):
            wanted = {
                "text": "some text in quotes",
                "id": "a Discord ID (a whole number, no quotes)",
                "number": "a number of zero or more (no quotes)",
            }[kind]
            problems.append(f"{where} should be {wanted} ({explanation}).")

    # A few extra checks that need more than the kind of value.
    prices = _get_section(data, "prices") or {}
    market = prices.get("default_market")
    if isinstance(market, str) and market.upper() not in EXCHANGES:
        problems.append(
            f"[prices] default_market is \"{market}\", which is not a known market. "
            f"Use one of: {', '.join(EXCHANGES)}."
        )
    share = prices.get("target_share")
    if _kind_is_right(share, "number") and share > 1:
        problems.append("[prices] target_share should be between 0 and 1 (0.10 means 10%).")
    # The admin channel is public. A copy-paste slip here would make every report public.
    channels = _get_section(data, "channels") or {}
    if _kind_is_right(channels.get("reports"), "id") and \
            channels["reports"] == channels.get("admin"):
        problems.append(
            "[channels] reports and [channels] admin are the same channel. Reports are private and "
            "the admin channel is public, so reports needs the ID of its own private channel.")
    for section_name, keys, limit in LENGTH_LIMITS:
        section = _get_section(data, section_name) or {}
        for key in keys:
            value = section.get(key)
            if isinstance(value, str) and len(value) > limit:
                problems.append(
                    f"[{section_name}] {key} is {len(value)} characters; Discord allows {limit}.")
    for key in ("pull_every_hours", "stale_after_days"):
        value = prices.get(key)
        if _kind_is_right(value, "number") and value == 0:
            problems.append(f"[prices] {key} should be more than 0.")
    return problems


def validate_triggers(data: dict) -> list[str]:
    """Check the [[triggers]] list and return problems in plain words (empty means all good)."""
    triggers = data.get("triggers", [])
    if not isinstance(triggers, list):
        return ["triggers should be a list of [[triggers]] blocks."]
    problems = []
    for number, trigger in enumerate(triggers, start=1):
        label = f"trigger {number} ({trigger.get('name', 'no name')})" \
            if isinstance(trigger, dict) else f"trigger {number}"
        if not isinstance(trigger, dict):
            problems.append(f"{label} is not written as a [[triggers]] block.")
            continue
        if not isinstance(trigger.get("name"), str) or not trigger["name"].strip():
            problems.append(f"{label} needs a name in quotes.")
        for key in ("words", "reactions", "messages"):
            value = trigger.get(key)
            if not isinstance(value, list) or not all(
                    isinstance(item, str) and item.strip() for item in value):
                problems.append(f"{label}: {key} should be a list of texts in quotes, "
                                f'like ["example"] (or [] for none).')
        if isinstance(trigger.get("words"), list) and not trigger["words"]:
            problems.append(f"{label} needs at least one word in words.")
        if trigger.get("reactions") == [] and trigger.get("messages") == []:
            problems.append(f"{label} needs at least one reaction or message.")
    return problems


def load_config(path: Path) -> dict:
    """Read config.toml, check it, and return the settings.

    Raises ConfigError with a plain-language message if the file is missing, cannot be read,
    or has missing or wrong settings.
    """
    if not path.exists():
        raise ConfigError(
            "The settings file is missing.\n\n"
            f"Fauna looked for it here:\n  {path}\n\n"
            "To fix this:\n"
            "  1. Make a copy of config.example.toml in the same folder.\n"
            "  2. Name the copy config.toml\n"
            f"  3. Open config.toml and replace {TOKEN_PLACEHOLDER} with the bot token.\n\n"
            "config.toml is never uploaded to GitHub, so the token stays on this computer."
        )
    try:
        with open(path, "rb") as file:
            data = tomllib.load(file)
    except tomllib.TOMLDecodeError as error:
        # The error text says which line is wrong. It never includes the token's value.
        raise ConfigError(
            "The settings file config.toml could not be read because something in it is "
            f"written wrongly:\n  {error}\n\n"
            "Check that line against config.example.toml. Text needs quotes, numbers do not."
        ) from None

    problems = validate_config(data) + validate_triggers(data)
    if problems:
        listed = "\n".join(f"  - {problem}" for problem in problems)
        raise ConfigError(
            f"The settings file config.toml has {len(problems)} problem(s):\n{listed}\n\n"
            "Compare it with config.example.toml, which has every setting with an explanation."
        )

    # Store the default market in capitals so "ic1" and "IC1" both work.
    data["prices"]["default_market"] = data["prices"]["default_market"].upper()
    return data


def token_is_placeholder(config: dict) -> bool:
    """True if the token in config.toml is still the template's placeholder.

    Fauna needs a real token only to connect to Discord (from Step 2), so this is checked there.
    """
    return config["discord"]["token"].strip() == TOKEN_PLACEHOLDER
