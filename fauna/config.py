"""Loads the three settings files and checks them.

  config.toml   every setting and phrase (cooldowns, thresholds, wording). On GitHub.
  server.toml   the IDs of the server Fauna runs in. A copy of server.test.toml or server.icon.toml.
  token.toml    the bot token. Secret, never uploaded.

This module reads them, checks that every required setting is there and has the right kind of
value, and joins them into one table. If something is wrong, it raises a ConfigError whose message
explains the problem in plain words, so the person starting Fauna knows exactly what to fix.
No message ever shows the token.
"""

import re
import tomllib
from pathlib import Path

# The six markets (exchanges) that the price data covers. These are facts about the game,
# not settings, so they live here rather than in config.toml.
EXCHANGES = ("IC1", "NC1", "CI1", "AI1", "CI2", "NC2")

CONFIG_FILE, SERVER_FILE, TOKEN_FILE = "config.toml", "server.toml", "token.toml"
TOKEN_EXAMPLE_FILE = "token.example.toml"

# The files that go to GitHub, or are copied from one that does. None may hold the token.
TOKEN_FREE_FILES = (CONFIG_FILE, SERVER_FILE, "server.test.toml", "server.icon.toml")

# The placeholder written in token.example.toml where the real token goes, and the one written in a
# server file for an ID that is not known yet.
TOKEN_PLACEHOLDER = "PASTE_TOKEN_HERE"
ID_PLACEHOLDER = 0

# A line that sets a token, also when it is switched off with a # in front.
TOKEN_LINE = re.compile(r"""^[#\s]*(discord\s*\.\s*)?["']?token["']?\s*=""",
                        re.IGNORECASE | re.MULTILINE)

# What to do when a file is missing.
HOW_TO_MAKE = {
    CONFIG_FILE: "It is part of Fauna on GitHub. Pull the newest version to get it back.",
    SERVER_FILE: "Copy server.test.toml (the test server) or server.icon.toml (ICON) in the same "
                 "folder,\n    and name the copy server.toml",
    TOKEN_FILE: "Copy token.example.toml in the same folder, name the copy token.toml, and paste "
                "the bot token\n    into it. token.toml is never uploaded to GitHub.",
}

TOKEN_FILE_SHAPE = ('It should hold one line, with the bot token between the quotes: '
                    'token = "..."')

# Every required setting: (section, name, kind of value, short explanation).
# "id" means a Discord ID (a whole number). "number" means any number (like 6 or 0.10).
# These are the settings in server.toml. Its sections may not be in config.toml, or the other way
# round, so two files can never disagree.
SERVER_SETTINGS = [
    ("discord", "guild_id", "id", "the server ID"),
    ("channels", "welcome", "id", "the welcome channel ID"),
    ("channels", "rules", "id", "the rules channel ID"),
    ("channels", "admin", "id", "the admin/alerts channel ID"),
    ("channels", "reports", "id", "the private reports channel ID"),
    ("roles", "moderator", "id", "the moderator role ID"),
]
SERVER_SECTIONS = ("discord", "channels", "roles")

# These are the settings in config.toml.
REQUIRED_SETTINGS = [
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
    "text_label", "refused", "added", "edited", "removed", "unknown", "name_taken", "blank", "not_saved",
    "post_failed", "submitted_by", "edited_by", "list_header", "list_empty", "cooldown",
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
    for key in ("description", "public_header", "moderator_header", "editor_header",
                "owner_header", "line",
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
    """Raised when a settings file is missing or has a problem. The message is meant for people."""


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


def check_required(data: dict, settings: list) -> list[str]:
    """Check that every setting in a list is there and has the right kind of value.

    We collect every problem instead of stopping at the first one, so they can all be fixed at once.
    """
    problems = []
    for section_name, key, kind, explanation in settings:
        section = _get_section(data, section_name)
        where = f"[{section_name}] {key}"
        if section is None or key not in section:
            problems.append(f"{where} is missing ({explanation}).")
            continue
        if kind == "id" and section[key] == ID_PLACEHOLDER:
            problems.append(f"{where} is still the placeholder {ID_PLACEHOLDER} ({explanation}). "
                            "Fill in the real ID.")
        elif not _kind_is_right(section[key], kind):
            wanted = {
                "text": "some text in quotes",
                "id": "a Discord ID (a whole number, no quotes)",
                "number": "a number of zero or more (no quotes)",
            }[kind]
            problems.append(f"{where} should be {wanted} ({explanation}).")
    return problems


def validate_server(data: dict) -> list[str]:
    """Check server.toml and return a list of problems in plain words (empty means all good)."""
    problems = check_required(data, SERVER_SETTINGS)
    problems += [f"{name} does not belong in this file. Move it to {CONFIG_FILE}."
                 for name in data if name not in SERVER_SECTIONS
                 and name.lower() != "token"]  # a token has its own message, see find_exposed_tokens
    # The Archive editor role is optional, but if it is there it has to be an ID.
    roles = _get_section(data, "roles") or {}
    if "archive_editor" in roles and not _kind_is_right(roles["archive_editor"], "id"):
        problems.append("[roles] archive_editor should be a Discord ID (a whole number, no quotes). "
                        "To run without Archive editors, put a # in front of the line.")
    # The admin channel is public. A copy-paste slip here would make every report public.
    channels = _get_section(data, "channels") or {}
    if _kind_is_right(channels.get("reports"), "id") and \
            channels["reports"] == channels.get("admin"):
        problems.append(
            "[channels] reports and [channels] admin are the same channel. Reports are private and "
            "the admin channel is public, so reports needs the ID of its own private channel.")
    return problems


def validate_token(data: dict) -> list[str]:
    """Check token.toml: one line, holding some text. The message never says what was found."""
    if set(data) == {"token"} and _kind_is_right(data["token"], "text"):
        return []
    return [TOKEN_FILE_SHAPE]


def validate_config(data: dict) -> list[str]:
    """Check config.toml and return a list of problems in plain words (empty means all good)."""
    problems = check_required(data, REQUIRED_SETTINGS)
    problems += [f"[{name}] does not belong in this file. The server's IDs go in {SERVER_FILE}."
                 for name in SERVER_SECTIONS if name in data]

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


def find_exposed_tokens(folder: Path) -> list[str]:
    """Look for a bot token in the files that go to GitHub. Returns problems (empty means none).

    The text itself is searched, so a token is also noticed in a file with a typing mistake in it.
    """
    def text_of(name: str) -> str:
        """The file as text, or "" if it is not there (a missing file is reported elsewhere)."""
        path = folder / name
        return path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""

    exposed = [name for name in TOKEN_FREE_FILES if TOKEN_LINE.search(text_of(name))]
    example = text_of(TOKEN_EXAMPLE_FILE)
    if example and TOKEN_PLACEHOLDER not in example:
        exposed.append(TOKEN_EXAMPLE_FILE)
    return [
        f"There is a bot token in {name}, and that kind of file goes to GitHub.\n"
        f"    Move the token to {TOKEN_FILE} and take it out of {name}. If it was already uploaded,\n"
        "    reset the token in the Discord developer portal (Bot page > Reset Token)."
        for name in exposed
    ]


def read_settings_file(path: Path) -> dict:
    """Read one of the three files. Raises ConfigError if it is missing or cannot be read."""
    if not path.exists():
        raise ConfigError(f"{path.name} is missing. Fauna looked for it here: {path}\n"
                          f"    {HOW_TO_MAKE[path.name]}")
    try:
        # "utf-8-sig" also copes with the invisible marker some editors add at the start.
        return tomllib.loads(path.read_text(encoding="utf-8-sig"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
        if path.name == TOKEN_FILE:
            # Never repeat anything from this file, not even Python's own explanation.
            raise ConfigError(f"{TOKEN_FILE} could not be read. {TOKEN_FILE_SHAPE}") from None
        reason = error if isinstance(error, tomllib.TOMLDecodeError) else "it is not saved as UTF-8"
        raise ConfigError(
            f"{path.name} could not be read because something in it is written wrongly: {reason}\n"
            "    Check that line. Text needs quotes, numbers do not."
        ) from None


def load_config(path: Path) -> dict:
    """Read config.toml and the two files next to it, check them, and return all the settings.

    path: where config.toml is. server.toml and token.toml are looked for in the same folder.

    The result is one table: the server's sections and the token are added to those of config.toml.
    Raises ConfigError with a plain-language message that lists everything that is wrong.
    """
    checks = {
        CONFIG_FILE: lambda data: validate_config(data) + validate_triggers(data),
        SERVER_FILE: validate_server,
        TOKEN_FILE: validate_token,
    }
    problems = find_exposed_tokens(path.parent)
    loaded = {}
    for name, check in checks.items():
        try:
            loaded[name] = read_settings_file(path.parent / name)
        except ConfigError as error:
            problems.append(str(error))
        else:
            problems += [f"{name}: {problem}" for problem in check(loaded[name])]
    if problems:
        listed = "\n".join(f"  - {problem}" for problem in problems)
        raise ConfigError(f"The settings files have {len(problems)} problem(s):\n{listed}")

    config = {**loaded[CONFIG_FILE], **loaded[SERVER_FILE]}
    config["discord"] = {**config["discord"], "token": loaded[TOKEN_FILE]["token"]}
    # Store the default market in capitals so "ic1" and "IC1" both work.
    config["prices"]["default_market"] = config["prices"]["default_market"].upper()
    return config


def token_is_placeholder(config: dict) -> bool:
    """True if token.toml still has the example's placeholder.

    Fauna needs a real token only to connect to Discord, so this is checked last, just before that.
    """
    return config["discord"]["token"].strip() == TOKEN_PLACEHOLDER
