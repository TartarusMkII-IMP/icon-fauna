"""A tiny pretend Discord for testing Fauna, without the internet and without a bot token.

It has the two parts that discord.py talks to: a web address that takes commands (the "HTTP API") and a
live line that sends events (the "gateway"). Both run inside this computer, on the address 127.0.0.1,
which always means "this computer itself".

It only knows what is written here, so a pass is a good sign, not proof of how the real Discord behaves.
basic_check.py and round_1_4.py use it. README.md in this folder says how to run them.
"""

import asyncio
import itertools
import json
import os
import socket
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from aiohttp import WSMsgType, web

PROJECT = Path(__file__).resolve().parents[2]  # the icon-fauna folder
sys.path.insert(0, str(PROJECT))  # so that "import fauna" finds Fauna
sys.dont_write_bytecode = True
sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # so that emojis can be shown everywhere

PRICE_ADDRESS = "https://refined-prun.github.io/refined-prices/all.json"  # as written in config.toml

# --------------------------------------------------------------------------- safety
# Some computers send internet traffic through a go-between (a "proxy"). That would send Fauna's
# requests somewhere else, so it is switched off for this run.
os.environ["no_proxy"] = os.environ["NO_PROXY"] = "*"

_real_lookup = socket.getaddrinfo


def _lookup_only_here(host, *args, **kwargs):
    """Refuse to look up any address but this computer, so Fauna cannot reach the real Discord."""
    if host not in ("127.0.0.1", b"127.0.0.1", None):
        raise OSError(f"BLOCKED lookup of {host}")
    return _real_lookup(host, *args, **kwargs)


socket.getaddrinfo = _lookup_only_here

# --------------------------------------------------------------------------- made-up IDs
GUILD = 10**17 + 1
CHANNELS = {"welcome": 10**17 + 11, "rules": 10**17 + 12, "admin": 10**17 + 13, "reports": 10**17 + 14,
            "general": 10**17 + 15}
MODERATOR, EDITOR = 10**17 + 21, 10**17 + 22  # roles
BOT = 10**17 + 31
_ids = itertools.count(10**18)


def new_id():
    """A new made-up ID. Discord sends IDs as text."""
    return str(next(_ids))


def now():
    """The time right now, written the way Discord and the price file write it."""
    return datetime.now(timezone.utc).isoformat()


# --------------------------------------------------------------------------- people and messages
def user(user_id, name, bot=False):
    """A Discord account, as Discord describes it."""
    return {"id": str(user_id), "username": name, "discriminator": "0", "global_name": name, "avatar": None,
            "bot": bot}


def member(user_id, name, roles=(), bot=False):
    """An account that is in the pretend server, with its roles."""
    return {"user": user(user_id, name, bot), "roles": [str(role) for role in roles], "joined_at": now(),
            "deaf": False, "mute": False, "flags": 0, "nick": None, "avatar": None, "permissions": "0"}


def message(channel_id, content, author, **more):
    """A message in a channel."""
    return {"id": new_id(), "channel_id": str(channel_id), "content": content, "author": author,
            "timestamp": now(), "edited_timestamp": None, "tts": False, "mention_everyone": False,
            "mentions": [], "mention_roles": [], "attachments": [], "embeds": [], "pinned": False, "type": 0,
            "flags": 0, "components": [], **more}


def role(role_id, name):
    """A role in the pretend server."""
    return {"id": str(role_id), "name": name, "permissions": "0", "position": 1, "color": 0,
            "colors": {"primary_color": 0, "secondary_color": None, "tertiary_color": None}, "hoist": False,
            "managed": False, "mentionable": False, "flags": 0}


def channel(channel_id, name):
    """A text channel in the pretend server."""
    return {"id": str(channel_id), "type": 0, "name": name, "position": 0, "permission_overwrites": [],
            "parent_id": None, "nsfw": False}


def as_json(data, status=200):
    """An answer to one of Fauna's requests."""
    return web.Response(body=json.dumps(data).encode(), status=status, content_type="application/json")


class PretendDiscord:
    """The pretend server: it answers Fauna, and remembers everything she asked for in `log`."""

    def __init__(self, members):
        """Set up a server with these members. Nothing runs until start()."""
        self.members = members
        self.log = []  # every request Fauna made, in order
        self.unknown = []  # requests this file has no answer for
        self.commands = []  # the slash commands she registered
        self.fail_channels = set()  # channels where posting is refused, to test failures
        self.prices = None  # the price file; None means the price source is down
        self.live_line = None  # the gateway connection, once she connects
        self.event_numbers = itertools.count(1)
        self.news = asyncio.Event()  # set whenever a new request arrives

    async def start(self):
        """Start listening, on a free port that the computer picks."""
        app = web.Application(client_max_size=30 * 2**20)
        app.router.add_get("/gateway", self.gateway)
        app.router.add_get("/all.json", self.price_file)
        app.router.add_route("*", "/api/{rest:.*}", self.api)
        self.runner = web.AppRunner(app)
        await self.runner.setup()
        await web.TCPSite(self.runner, "127.0.0.1", 0).start()
        self.port = self.runner.addresses[0][1]

    async def stop(self):
        """Stop listening."""
        await self.runner.cleanup()

    async def price_file(self, request):
        """Stands in for refined-prices."""
        return web.Response(status=500) if self.prices is None else web.Response(body=self.prices)

    # ----------------------------------------------------------------------- answering Fauna
    async def api(self, request):
        """Write down one request from Fauna, and answer it the way Discord would."""
        path, method = request.path.removeprefix("/api/v10"), request.method
        files, body = {}, None
        if request.content_type.startswith("multipart"):  # a request with a file, such as the /mat picture
            async for part in await request.multipart():
                raw = await part.read()
                if part.name == "payload_json":
                    body = json.loads(raw)
                else:
                    files[part.filename] = raw
        elif request.can_read_body:
            body = await request.json()
        self.log.append({"method": method, "path": path, "body": body, "files": files,
                         "auth": request.headers.get("Authorization")})
        self.news.set()

        parts = path.strip("/").split("/")
        fauna = user(BOT, "Pretend Fauna", bot=True)
        said = ((body.get("data") or body).get("content") or "") if isinstance(body, dict) else ""
        if len(said) > 2000:  # Discord refuses these, so this does too
            return as_json({"code": 50035, "message": "Invalid Form Body"}, status=400)
        if path == "/users/@me":  # who am I?
            return as_json(fauna)
        if path == "/oauth2/applications/@me":  # which application do I belong to?
            return as_json({"id": str(BOT), "name": "x", "icon": None, "description": "", "bot_public": False,
                            "bot_require_code_grant": False, "verify_key": "", "flags": 0,
                            "owner": user(1, "o"), "summary": "", "team": None})
        if parts[0] == "applications" and parts[-1] == "commands" and method == "PUT":  # her commands
            self.commands = [{"id": new_id(), "application_id": str(BOT), "version": "1",
                              "guild_id": str(GUILD), "default_member_permissions": None, "description": "",
                              **command} for command in body]
            return as_json(self.commands)
        if parts[0] == "channels" and parts[2:] == ["messages"] and method == "POST":  # a post
            if int(parts[1]) in self.fail_channels:
                return as_json({"code": 50013, "message": "Missing Permissions"}, status=403)
            return as_json(message(parts[1], said, fauna))
        if parts[0] == "channels" and "reactions" in parts and method == "PUT":  # a reaction
            return web.Response(status=204)
        if parts[0] == "interactions":  # the first answer to a command or form
            answer = {"interaction": {"id": parts[1], "type": 2}}
            if body["type"] == 4:
                answer["resource"] = {"type": 4, "message": message(CHANNELS["general"], said, fauna)}
            return as_json(answer)
        if parts[0] == "webhooks" and method == "POST":  # later answers to the same command
            return as_json(message(CHANNELS["general"], said, fauna))
        self.unknown.append((method, path))
        return as_json({"code": 0, "message": "the pretend Discord does not know this"}, status=404)

    # ----------------------------------------------------------------------- sending events to Fauna
    async def send(self, event, data):
        """Tell Fauna that something happened."""
        await self.live_line.send_str(
            json.dumps({"op": 0, "t": event, "s": next(self.event_numbers), "d": data}))

    async def gateway(self, request):
        """The live line: greet Fauna, let her log in, and describe the server to her."""
        line = web.WebSocketResponse()
        await line.prepare(request)
        self.live_line = line
        await line.send_str(json.dumps({"op": 10, "d": {"heartbeat_interval": 41250}}))
        async for received in line:
            if received.type != WSMsgType.TEXT:
                continue
            kind = json.loads(received.data)["op"]
            if kind == 1:  # "are you still there?"
                await line.send_str(json.dumps({"op": 11}))
            if kind == 2:  # she logs in
                await self.send("READY", {
                    "v": 10, "user": user(BOT, "Pretend Fauna", bot=True), "session_id": "s",
                    "resume_gateway_url": f"ws://127.0.0.1:{self.port}/gateway",
                    "guilds": [{"id": str(GUILD), "unavailable": True}],
                    "application": {"id": str(BOT), "flags": 0}})
                await self.send("GUILD_CREATE", self.server())
        return line

    def server(self):
        """The whole pretend server, as Discord describes one: roles, members and channels."""
        members = self.members + [member(BOT, "Pretend Fauna", bot=True)]
        return {
            "id": str(GUILD), "name": "Pretend server", "owner_id": "1", "unavailable": False,
            "member_count": len(members), "members": members,
            "roles": [role(GUILD, "@everyone"), role(MODERATOR, "mod"), role(EDITOR, "ed")],
            "channels": [channel(channel_id, name) for name, channel_id in CHANNELS.items()],
            "emojis": [], "features": [], "threads": [], "presences": [], "voice_states": [],
            "stage_instances": [], "guild_scheduled_events": [], "soundboard_sounds": [], "stickers": [],
            "verification_level": 0, "default_message_notifications": 0, "explicit_content_filter": 0,
            "mfa_level": 0, "premium_tier": 0, "preferred_locale": "en-US", "nsfw_level": 0,
            "afk_timeout": 60, "system_channel_flags": 0, "large": False, "joined_at": now()}

    # ----------------------------------------------------------------------- what a person does
    async def say(self, who, text, where="general"):
        """Someone posts a message."""
        post = message(CHANNELS[where], text, who["user"], guild_id=str(GUILD),
                       member={key: value for key, value in who.items() if key != "user"})
        await self.send("MESSAGE_CREATE", post)
        return post

    async def interact(self, who, kind, data):
        """Someone uses a command or sends a form. Returns a code that her answers can be found with."""
        code = "code" + new_id()
        await self.send("INTERACTION_CREATE", {
            "id": new_id(), "application_id": str(BOT), "type": kind, "token": code, "version": 1,
            "guild_id": str(GUILD), "channel": {"id": str(CHANNELS["general"]), "type": 0, "name": "general"},
            "channel_id": str(CHANNELS["general"]), "member": who, "data": data,
            "attachment_size_limit": 10485760, "locale": "en-US", "entitlements": [],
            "authorizing_integration_owners": {}, "context": 0})
        return code

    def command(self, name):
        """One of the commands Fauna registered."""
        return next(command for command in self.commands if command["name"] == name)

    async def slash(self, who, name, /, typing=None, **options):
        """Someone uses a slash command, or (with `typing`) is still typing one of its options."""
        filled_in = [{"name": key, "type": 3, "value": value, **({"focused": True} if key == typing else {})}
                     for key, value in options.items()]
        return await self.interact(who, 4 if typing else 2, {
            "id": self.command(name)["id"], "name": name, "type": 1, "guild_id": str(GUILD),
            "options": filled_in})

    async def right_click(self, who, name, post):
        """Someone right-clicks a message and picks one of Fauna's commands."""
        return await self.interact(who, 2, {
            "id": self.command(name)["id"], "name": name, "type": 3, "guild_id": str(GUILD),
            "target_id": post["id"], "resolved": {"messages": {post["id"]: post}}})

    async def submit(self, who, form, *texts):
        """Someone fills in a form with these texts, from top to bottom, and sends it."""
        texts, filled_in = iter(texts), []
        for part in form["components"]:
            if part["type"] == 18:  # a label with a text box
                filled_in.append({"type": 18, "id": 1, "component": {
                    "type": 4, "id": 2, "custom_id": part["component"]["custom_id"], "value": next(texts)}})
            else:
                filled_in.append({"type": part["type"], "id": 3})
        return await self.interact(who, 5, {"custom_id": form["custom_id"], "components": filled_in})

    # ----------------------------------------------------------------------- waiting for Fauna
    async def wait(self, test, what, seconds=10, start=0):
        """Wait for a request that passes `test`, skipping the first `start` requests."""
        end = time.monotonic() + seconds
        while True:
            for request in self.log[start:]:
                if test(request):
                    return request
            left = end - time.monotonic()
            if left <= 0:
                raise AssertionError("never happened: " + what)
            self.news.clear()
            try:
                await asyncio.wait_for(self.news.wait(), left)
            except asyncio.TimeoutError:
                pass

    async def answers(self, code, count=1):
        """Wait for the first answers to one command or form."""
        end = time.monotonic() + 15
        while True:
            got = [request for request in self.log if code in request["path"]]
            if len(got) >= count:
                return got
            assert time.monotonic() < end, f"only {len(got)} of {count} answers"
            await asyncio.sleep(0.02)


# --------------------------------------------------------------------------- starting Fauna in it
def redirect(port):
    """Point discord.py at the pretend Discord.

    These two addresses are the only things changed in discord.py. They are internal details of it, so
    check this function first if the tools stop working after an upgrade.
    """
    import yarl
    from discord.gateway import DiscordWebSocket
    from discord.http import Route
    Route.BASE = f"http://127.0.0.1:{port}/api/v10"
    DiscordWebSocket.DEFAULT_GATEWAY = yarl.URL(f"ws://127.0.0.1:{port}/gateway")


def fresh_prices():
    """The sample price file from the automated tests, with today's date so that it is not stale."""
    data = json.loads((PROJECT / "tests/fixtures/all.json").read_bytes())
    for entry in data:
        entry["Timestamp"] = now()
    return json.dumps(data).encode()


def write_settings(folder, port):
    """Write the three settings files for the pretend server into a temporary folder.

    config.toml is the real one (it holds no secrets), with the price address swapped. The other two are
    made up. Returns where Fauna should keep her own files: in the same folder.
    """
    settings = (PROJECT / "config.toml").read_text(encoding="utf-8")
    assert PRICE_ADDRESS in settings, "the price address in config.toml has changed"
    (folder / "config.toml").write_text(
        settings.replace(PRICE_ADDRESS, f"http://127.0.0.1:{port}/all.json"), encoding="utf-8")
    channels = "".join(f"{key}={CHANNELS[key]}\n" for key in ("welcome", "rules", "admin", "reports"))
    (folder / "server.toml").write_text(f"[discord]\nguild_id={GUILD}\n[channels]\n{channels}"
                                        f"[roles]\nmoderator={MODERATOR}\narchive_editor={EDITOR}\n")
    (folder / "token.toml").write_text('token = "fake-token"\n')
    return {key: folder / f"{key}.json" for key in ("prices", "state", "archive")}


def posted(where, text):
    """A test for wait(): Fauna posted this text in this channel."""
    return lambda request: (request["path"] == f"/channels/{CHANNELS[where]}/messages"
                            and text in (request["body"]["content"] or ""))


async def start_fauna(discord, folder, paths, emojis):
    """Start Fauna's real, unchanged bot class, and wait until she is online and has prices.

    `emojis` is the text of her emoji list. Returns (the bot, the running task).
    """
    from fauna.bot import FaunaBot
    from fauna.config import load_config
    from fauna.features.arch import load_archive
    from fauna.features.matemojis import load_mat_emojis
    from fauna.names import load_materials
    from fauna.state import load_state

    (folder / "mat_emojis.csv").write_text(emojis, encoding="utf-8")
    pulled, seen = asyncio.Event(), len(discord.log)
    bot = FaunaBot(load_config(folder / "config.toml"), load_materials(PROJECT / "data/materials.csv"), None,
                   load_state(paths["state"]), paths, on_pull=lambda prices, state: pulled.set(),
                   archive=load_archive(paths["archive"]),
                   mat_emojis=load_mat_emojis(folder / "mat_emojis.csv")[0])

    async def run():
        """Keep her running until the task is cancelled."""
        async with bot:
            await bot.start("fake-token")
    task = asyncio.create_task(run())
    try:
        await discord.wait(posted("admin", "I am online"), "her online post", 30, seen)
        await asyncio.wait_for(pulled.wait(), 20)
    except BaseException:
        if task.done() and not task.cancelled() and task.exception():
            raise task.exception()  # she crashed: that says more than "never happened"
        raise
    return bot, task


async def stop_fauna(task):
    """Stop Fauna the way Ctrl+C does."""
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass
