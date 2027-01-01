"""Tests for the Archive: the rules, the saved file, the form and the five commands.

Discord is replaced by fakes, so nothing here needs a connection.
"""

import asyncio
import json
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import discord
import pytest

from tests.conftest import FIXTURES
from fauna import __main__ as start
from fauna.bot import FaunaBot
from fauna.config import ConfigError, load_config
from fauna.features import arch as arch_module
from fauna.features.arch import (
    ArchiveFileError, ArchiveProblem, Response, ResponseForm, Signer, list_messages, load_archive,
    name_key, save_archive, signature, signed_messages, suggest_names, with_response, without_response,
)
from fauna.names import load_materials
from fauna.state import DEFAULT_STATE

DISABLED = "This function is currently disabled."
REFUSED = "Sorry, this command is for moderators and Archive editors only."
UNKNOWN = "There is no response with that name in the archive."
NOON = datetime(2027, 1, 1, 12, tzinfo=timezone.utc)  # the time on Fauna's fake clock
DATE = "<t:1798804800:D>"                             # how she writes that moment for Discord


@pytest.fixture
def config(config_path):
    return load_config(config_path)


def archive_of(*names):
    """An Archive holding these names, each with a text of its own."""
    return {name_key(name): Response(name, f"Text of {name}") for name in names}


@pytest.fixture
def bot(config, tmp_path, monkeypatch):
    state = {**DEFAULT_STATE, "features": {}, "alerts": {}}
    made = FaunaBot(config, load_materials(FIXTURES / "sample_materials.csv"), None, state,
                    {"prices": tmp_path / "p.json", "state": tmp_path / "s.json",
                     "archive": tmp_path / "data" / "archive.json"},
                    archive=archive_of("Rules", "Trade guide"))
    monkeypatch.setattr(made, "now_utc", lambda: NOON.replace(microsecond=5))
    return made


class Person:
    """A fake interaction: who is asking, and everything they (or the channel) were shown."""

    def __init__(self, roles=(), user_id=42, fail_first=False, name="Ana", members=None):
        """`members` are the names people use in the server now: {user ID: name}."""
        self.user = SimpleNamespace(id=user_id, display_name=name,
                                    roles=[SimpleNamespace(id=r) for r in roles])
        now = {key: SimpleNamespace(display_name=value) for key, value in (members or {}).items()}
        self.guild = SimpleNamespace(get_member=now.get)
        self.sent, self.modals = [], []
        self.fail_first = fail_first
        self.response = SimpleNamespace(send_message=self._send, send_modal=self._modal)
        self.followup = SimpleNamespace(send=self._send)

    async def _send(self, text, ephemeral=False, allowed_mentions=None):
        if self.fail_first:
            self.fail_first = False
            raise discord.HTTPException(SimpleNamespace(status=400, reason="Bad Request"), "no")
        self.sent.append(SimpleNamespace(text=text, private=ephemeral, mentions=allowed_mentions))

    async def _modal(self, modal):
        self.modals.append(modal)

    @property
    def texts(self):
        return [message.text for message in self.sent]


@pytest.fixture
def moderator(config):
    return lambda **more: Person([config["roles"]["moderator"]], **more)


def run(bot, command, person, *args):
    asyncio.run(bot.tree.get_command(command, guild=bot.guild).callback(person, *args))


def submit(bot, person, name, text, editing=None):
    """Fill in and send the form, as /archadd (or /archedit `editing`) would."""
    async def go():
        form = ResponseForm(bot, bot.archive[name_key(editing)] if editing else None)
        form.name_box._value, form.text_box._value = name, text
        await form.on_submit(person)
    asyncio.run(go())


# --- Names and texts ---------------------------------------------------------

def test_spaces_at_the_ends_are_removed():
    assert with_response({}, "  Rules ", "\n Be kind. ") == {"rules": Response("Rules", "Be kind.")}


@pytest.mark.parametrize("name, text", [("   ", "text"), ("name", " \n "), ("", "")])
def test_blank_name_or_text_is_refused(name, text):
    with pytest.raises(ArchiveProblem, match="blank"):
        with_response({}, name, text)


def test_a_name_with_other_capitals_is_taken():
    with pytest.raises(ArchiveProblem, match="name_taken"):
        with_response(archive_of("Rules"), "RULES", "text")


def test_renaming_to_a_taken_name_is_refused():
    with pytest.raises(ArchiveProblem, match="name_taken"):
        with_response(archive_of("Rules", "Guide"), "guide", "text", replacing="Rules")


def test_changing_only_the_capitals_of_its_own_name_is_fine():
    changed = with_response(archive_of("Rules"), "RULES", "new", replacing="Rules")
    assert changed == {"rules": Response("RULES", "new")}


def test_the_original_is_never_changed():
    """Nothing may change in use until the new version is safely on disk."""
    original = archive_of("Rules")
    with_response(original, "New", "text")
    without_response(original, "Rules")
    assert original == archive_of("Rules")


# --- Suggestions -------------------------------------------------------------

def test_suggestion_order():
    names = archive_of("my rat", "Rations", "RAT", "rat care", "Guide")
    assert suggest_names("rat", names) == ["RAT", "rat care", "Rations", "my rat"]


def test_an_empty_box_shows_the_first_25():
    names = archive_of(*[f"name {number:02}" for number in range(40, 0, -1)])
    assert suggest_names("", names) == [f"name {number:02}" for number in range(1, 26)]
    assert len(suggest_names("name", names)) == 25


def suggestions(bot, command, text):
    callback = bot.tree.get_command(command, guild=bot.guild)._params["name"].autocomplete
    return [choice.value for choice in asyncio.run(callback(Person(), text))]


@pytest.mark.parametrize("command", ["arch", "archedit", "archremove"])
def test_suggestions_through_the_bot(bot, command):
    assert suggestions(bot, command, "") == ["Rules", "Trade guide"]
    assert suggestions(bot, command, "GUIDE") == ["Trade guide"]
    bot.state["features"]["archive"] = False
    assert suggestions(bot, command, "") == []


# --- The list ----------------------------------------------------------------

def test_list_is_alphabetical_and_escaped(config):
    phrases = config["phrases"]["arch"]
    assert list_messages(archive_of("beta", "*Alpha*"), phrases) == [
        "**Archive**\n\\*Alpha\\*\nbeta"]
    assert list_messages({}, phrases) == ["The archive is empty."]


def test_a_long_list_is_split_between_lines(config):
    names = [f"{number:03} " + "x" * 40 for number in range(120)]
    messages = list_messages(archive_of(*names), config["phrases"]["arch"])
    assert len(messages) > 1 and all(len(message) <= 2000 for message in messages)
    assert "\n".join(messages).split("\n") == ["**Archive**"] + names


def test_list_is_private(bot):
    bot.archive = archive_of(*[f"{number:03} " + "x" * 40 for number in range(120)])
    person = Person()
    run(bot, "archlist", person)
    assert len(person.sent) > 1 and all(message.private for message in person.sent)


# --- The saved file ----------------------------------------------------------

def test_missing_file_is_an_empty_archive(tmp_path):
    assert load_archive(tmp_path / "archive.json") == {}


def test_a_response_without_people_is_saved_as_before(tmp_path):
    path = tmp_path / "archive.json"
    save_archive(path, archive_of("Règles 🦌"))
    assert json.loads(path.read_text()) == [{"name": "Règles 🦌", "text": "Text of Règles 🦌"}]
    assert load_archive(path) == archive_of("Règles 🦌")


@pytest.mark.parametrize("content", [
    b'[{"name": "Rules", "te', b"", b"{}", b'[{"name": "Rules"}]', b'["Rules"]', b"\xff\xfe",
    b'[{"name": " ", "text": "x"}]',
    b'[{"name": "A", "text": "x"}, {"name": "a", "text": "y"}]',
    b'[{"name": "A", "text": "x", "submitted_by": "Ana"}]',
    b'[{"name": "A", "text": "x", "submitted_by": {"id": "1", "name": "Ana"}}]',
    b'[{"name": "A", "text": "x", "edited_by": {"id": 1}}]',
    b'[{"name": "A", "text": "x", "edited_by": null}]',
    b'[{"name": "A", "text": "x", "edited_by": {"id": 1, "name": "Ana", "when": "yesterday"}}]',
    b'[{"name": "A", "text": "x", "edited_by": {"id": 1, "name": "Ana", "when": 1798804800}}]',
    b'[{"name": "A", "text": "x", "edited_by": {"id": 1, "name": "Ana", "when": null}}]',
    b'[{"name": "A", "text": "x", "edited_by": {"id": 1, "name": "Ana", "when": "2027-01-01"}}]',
])
def test_damaged_file_stops_fauna_and_is_left_alone(
        tmp_path, monkeypatch, config_path, capsys, content):
    path = tmp_path / "archive.json"
    path.write_bytes(content)
    with pytest.raises(ArchiveFileError):
        load_archive(path)
    monkeypatch.setattr(start, "CONFIG_PATH", config_path)
    monkeypatch.setattr(start, "LOG_PATH", tmp_path / "logs" / "errors.log")
    monkeypatch.setattr(start, "ARCHIVE_PATH", path)
    assert start.main() == 1
    message = capsys.readouterr().err
    assert "Fauna cannot start" in message and str(path) in message
    assert path.read_bytes() == content


# --- Adding, editing, removing -------------------------------------------------

def test_add_works_at_once_and_after_a_restart(bot, moderator):
    person = moderator()
    submit(bot, person, " New *one* ", "Hello")
    assert person.texts == ["New \\*one\\* is now in the archive."] and person.sent[0].private
    reader = Person()
    run(bot, "arch", reader, "new *ONE*")
    assert reader.texts == [f"Hello\n-# Submitted by Ana, {DATE}"]
    assert load_archive(bot.paths["archive"]) == bot.archive and len(bot.archive) == 3


def test_edit_and_rename(bot, moderator):
    person = moderator()
    submit(bot, person, "Laws", "New text", editing="Rules")  # another moderator's response
    assert person.texts == ["Laws is updated."]
    reloaded = load_archive(bot.paths["archive"])
    assert reloaded["laws"] == Response("Laws", "New text", None, Signer(42, "Ana", NOON)) and "rules" not in reloaded


def test_edit_opens_the_form_filled_in(bot, moderator):
    person = moderator()
    run(bot, "archedit", person, "rules")
    form = person.modals[0]
    assert (form.title, form.name_box.value, form.text_box.value) == (
        "Edit a response", "Rules", "Text of Rules")


def test_add_form_and_its_limits(bot, moderator):
    person = moderator()
    run(bot, "archadd", person)
    form = person.modals[0].to_dict()
    assert form["title"] == "Add a response"
    boxes = [(label["label"], label["component"]["max_length"], label["component"]["required"])
             for label in form["components"]]
    assert boxes == [("Name", 50, True), ("Response text", 2000, True)]


def test_remove(bot, moderator):
    person = moderator()
    run(bot, "archremove", person, "RULES")
    assert person.texts == ["Rules is removed from the archive."] and person.sent[0].private
    assert list(load_archive(bot.paths["archive"])) == ["trade guide"]


@pytest.mark.parametrize("command", ["archedit", "archremove"])
def test_unknown_name_for_moderators(bot, moderator, command):
    person = moderator()
    run(bot, command, person, "nope")
    assert person.texts == [UNKNOWN] and person.sent[0].private and not person.modals


# --- Forms that cannot be saved ------------------------------------------------

def test_taken_name_returns_the_text(bot, moderator):
    before, person = dict(bot.archive), moderator()
    submit(bot, person, "RULES", "x" * 2000)
    assert person.texts == [
        "The archive already has a response with that name. Nothing was saved.", "x" * 2000]
    assert all(message.private for message in person.sent)
    assert bot.archive == before and not bot.paths["archive"].exists()


def test_blank_name_returns_the_text_and_blank_text_returns_nothing(bot, moderator):
    blank = "A response needs a name and a text. Nothing was saved."
    person = moderator()
    submit(bot, person, "  ", "My text")
    assert person.texts == [blank, "My text"]
    person = moderator()
    submit(bot, person, "Name", "   ")
    assert person.texts == [blank]


def test_removed_while_the_form_was_open(bot, moderator):
    person = moderator()

    async def go():
        form = ResponseForm(bot, bot.archive["rules"])
        bot.archive = without_response(bot.archive, "Rules")
        await form.on_submit(person)
    asyncio.run(go())
    assert person.texts == [UNKNOWN, "Text of Rules"]
    assert "rules" not in bot.archive


def test_last_of_two_edits_wins(bot, moderator):
    async def go():
        first, second = (ResponseForm(bot, bot.archive["rules"]) for _ in range(2))
        first.text_box._value, second.text_box._value = "first", "second"
        await first.on_submit(moderator())
        await second.on_submit(moderator())
    asyncio.run(go())
    assert bot.archive["rules"].text == "second"


def test_failed_save_keeps_the_old_list(bot, moderator, monkeypatch, caplog):
    def broken(path, responses):
        raise OSError("disk full")
    monkeypatch.setattr(arch_module, "save_archive", broken)
    before = dict(bot.archive)
    person = moderator()
    submit(bot, person, "New", "My text")
    run(bot, "archremove", person, "Rules")
    not_saved = "I could not save that change. Please try again."
    assert person.texts == [not_saved, "My text", not_saved]
    assert bot.archive == before and "disk full" in caplog.text


EDITOR_ROLE = 555


@pytest.mark.parametrize("configured", [True, False])
def test_others_are_refused(bot, configured):
    if configured:  # with or without the optional role, someone who has neither role is refused
        bot.config["roles"]["archive_editor"] = EDITOR_ROLE
    before = dict(bot.archive)
    for command, args in (("archadd", ()), ("archedit", ("Rules",)), ("archremove", ("Rules",))):
        person = Person([123])
        run(bot, command, person, *args)
        assert person.texts == [REFUSED] and person.sent[0].private and not person.modals
    # The role was taken away while the form was open: refused, and the text comes back.
    person = Person([123])
    submit(bot, person, "New", "My text")
    assert person.texts == [REFUSED, "My text"] and all(m.private for m in person.sent)
    assert bot.archive == before


def test_an_editor_can_do_all_three(bot):
    bot.config["roles"]["archive_editor"] = EDITOR_ROLE
    editor = Person([123, EDITOR_ROLE])
    run(bot, "archadd", editor)
    run(bot, "archedit", editor, "Rules")  # a response someone else made
    assert len(editor.modals) == 2
    submit(bot, editor, "New", "My text")
    submit(bot, editor, "Rules", "New rules", editing="Rules")
    run(bot, "archremove", editor, "Trade guide")
    assert editor.texts == ["New is now in the archive.", "Rules is updated.",
                            "Trade guide is removed from the archive."]
    assert set(bot.archive) == {"new", "rules"}


def test_an_editor_is_no_moderator(bot):
    bot.config["roles"]["archive_editor"] = EDITOR_ROLE
    for command, args in (("faunapull", ()), ("faunatoggle", (None, None))):
        editor = Person([EDITOR_ROLE])
        run(bot, command, editor, *args)
        assert editor.texts == ["Sorry, this command is for moderators only."]


def test_without_the_setting_the_role_means_nothing(bot):
    person = Person([EDITOR_ROLE])
    run(bot, "archadd", person)
    assert person.texts == [REFUSED] and not person.modals


# --- /arch -------------------------------------------------------------------

def test_arch_is_public_and_pings_nobody(bot):
    bot.archive = {"all": Response("All", "@everyone <@&1579104065642569829> <@42>")}
    person = Person()
    run(bot, "arch", person, " ALL ")
    message = person.sent[0]
    assert message.text == "@everyone <@&1579104065642569829> <@42>" and not message.private
    assert not (message.mentions.everyone or message.mentions.roles or message.mentions.users)


def test_unknown_name_is_private_and_starts_the_cooldown(bot, monkeypatch):
    clock = [1000.0]
    monkeypatch.setattr(bot, "clock_seconds", lambda: clock[0])
    person = Person()
    run(bot, "arch", person, "nope")
    clock[0] += 8
    run(bot, "arch", person, "Rules")
    assert person.texts == [UNKNOWN, "Please wait 12 more seconds before using /arch again."]
    assert all(message.private for message in person.sent)
    other = Person(user_id=7)
    run(bot, "arch", other, "Rules")  # someone else is not affected
    clock[0] += 12
    run(bot, "arch", person, "Rules")
    assert other.texts == ["Text of Rules"] and person.texts[-1] == "Text of Rules"


def test_failed_post_is_told_privately(bot, caplog):
    person = Person(fail_first=True)
    run(bot, "arch", person, "Rules")
    assert person.texts == ["I could not post that response."] and person.sent[0].private
    assert "Could not post" in caplog.text


def test_the_switch_covers_all_five(bot, moderator):
    bot.state["features"]["archive"] = False
    for command, args in (("arch", ("Rules",)), ("archlist", ()), ("archadd", ()),
                          ("archedit", ("Rules",)), ("archremove", ("Rules",))):
        person = moderator()
        run(bot, command, person, *args)
        assert person.texts == [DISABLED] and person.sent[0].private and not person.modals
    assert len(bot.archive) == 2  # the responses are kept


# --- Who submitted and edited a response ------------------------------------------

ANA, BEN = Signer(1, "Ana"), Signer(2, "Ben")  # without a date, as saved before Fauna kept it


def test_people_are_remembered_through_edits_and_a_rename(bot, moderator):
    """The submitter never changes, and the last editor is always the latest one. So do their dates."""
    ana, ben, cleo = (Signer(number, name, NOON + timedelta(days=number))
                      for number, name in ((1, "Ana"), (2, "Ben"), (3, "Cleo")))
    bot.now_utc = lambda: ana.when
    submit(bot, moderator(user_id=1, name="Ana"), "New", "one")
    assert load_archive(bot.paths["archive"])["new"] == Response("New", "one", ana, None)
    bot.now_utc = lambda: ben.when
    submit(bot, moderator(user_id=2, name="Ben"), "New", "two", editing="New")
    assert load_archive(bot.paths["archive"])["new"] == Response("New", "two", ana, ben)
    bot.now_utc = lambda: cleo.when
    submit(bot, moderator(user_id=3, name="Cleo"), "Renamed", "two", editing="New")
    assert load_archive(bot.paths["archive"])["renamed"] == Response("Renamed", "two", ana, cleo)
    assert load_archive(bot.paths["archive"]) == bot.archive


def test_a_file_from_before_names_still_works(bot, moderator):
    bot.paths["archive"].parent.mkdir()
    bot.paths["archive"].write_text('[{"name": "Old", "text": "Text"}]', encoding="utf-8")
    bot.archive = load_archive(bot.paths["archive"])
    submit(bot, moderator(user_id=2, name="Ben"), "Old", "New text", editing="Old")
    person = Person()
    run(bot, "arch", person, "old")
    assert person.texts == [f"New text\n-# Last edited by Ben, {DATE}"]


def test_a_file_from_before_dates_still_works(bot, moderator):
    """Names without a date stay as they are, in the message and in the file. An edit gets its date."""
    before = [{"name": "Old", "text": "Text", "submitted_by": {"id": 1, "name": "Ana"}}]
    bot.paths["archive"].parent.mkdir()
    bot.paths["archive"].write_text(json.dumps(before), encoding="utf-8")
    bot.archive = load_archive(bot.paths["archive"])
    save_archive(bot.paths["archive"], bot.archive)
    assert json.loads(bot.paths["archive"].read_text()) == before
    reader, later = Person(), Person(user_id=7)
    run(bot, "arch", reader, "old")
    submit(bot, moderator(user_id=2, name="Ben"), "Old", "Text", editing="Old")
    run(bot, "arch", later, "old")
    assert reader.texts == ["Text\n-# Submitted by Ana"]
    assert later.texts == [f"Text\n-# Submitted by Ana · Last edited by Ben, {DATE}"]
    assert json.loads(bot.paths["archive"].read_text())[0]["edited_by"] == {
        "id": 2, "name": "Ben", "when": "2027-01-01T12:00:00+00:00"}


def test_both_names_can_have_a_date(config):
    response = Response("A", "x", Signer(1, "Ana", NOON), Signer(2, "Ben", NOON + timedelta(days=2)))
    assert signature(response, lambda _: None, config["phrases"]["arch"]) == (
        f"-# Submitted by Ana, {DATE} · Last edited by Ben, <t:1798977600:D>")


def test_names_are_the_ones_used_now_or_the_saved_ones(bot):
    bot.archive = {"a": Response("A", "Text", ANA, BEN)}
    person = Person(members={1: "Ana the Great"})  # Ben has left the server
    run(bot, "arch", person, "a")
    assert person.texts == ["Text\n-# Submitted by Ana the Great · Last edited by Ben"]


def test_names_are_plain_text(config):
    phrases = config["phrases"]["arch"]
    line = signature(Response("A", "x", Signer(1, "**[ICON]** _x_ {name}")), lambda _: None, phrases)
    assert line == "-# Submitted by \\*\\*[ICON]\\*\\* \\_x\\_ {name}"
    line = signature(Response("A", "x", Signer(1, "<@123456789012345678> @everyone")),
                     lambda _: None, phrases)
    assert "<@1" not in line and "@everyone" not in line


def test_names_move_to_a_second_message_when_they_do_not_fit():
    line = "-# Submitted by Ana"
    fits = "x" * (2000 - 1 - len(line))
    assert signed_messages(fits, line) == [f"{fits}\n{line}"]
    assert signed_messages(fits + "x", line) == [fits + "x", line]
    assert signed_messages("x" * 2000, "") == ["x" * 2000]


def test_the_second_message_is_public_and_pings_nobody(bot):
    bot.archive = {"a": Response("A", "x" * 2000, ANA)}
    person = Person()
    run(bot, "arch", person, "a")
    assert person.texts == ["x" * 2000, "-# Submitted by Ana"]
    for message in person.sent:
        assert not message.private
        assert not (message.mentions.everyone or message.mentions.roles or message.mentions.users)


def test_a_second_message_that_fails_is_only_logged(bot, caplog):
    bot.archive = {"a": Response("A", "x" * 2000, ANA)}
    person = Person()

    async def broken(*args, **kwargs):
        raise discord.HTTPException(SimpleNamespace(status=400, reason="Bad Request"), "no")
    person.followup.send = broken
    run(bot, "arch", person, "a")
    assert person.texts == ["x" * 2000] and "Could not post the names" in caplog.text


# --- Settings ----------------------------------------------------------------

def test_too_long_form_wording_is_caught(config_path):
    text = config_path.read_text(encoding="utf-8")
    config_path.write_text(
        text.replace('add_title = "Add a response"', f'add_title = "{"x" * 46}"'), encoding="utf-8")
    with pytest.raises(ConfigError, match=r"add_title is 46 characters; Discord allows 45"):
        load_config(config_path)
