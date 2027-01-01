# The pretend Discord

These tools start the real Fauna and let her talk to a small pretend Discord inside the same computer.
Nothing goes over the internet, and no bot token is needed. They never open `token.toml`, `server.toml` or
Fauna's saved files.

Run these from the `icon-fauna` folder, after `uv sync`:

| Command | What it does |
|---|---|
| `uv run python tests/pretend_discord/basic_check.py` | 19 checks of most features |
| `uv run python tests/pretend_discord/round_1_4.py` | Attempts the PC tests F1 to F22 of round 1.4 (F8 and F21 only partly) |

Each takes a few seconds and prints `PASS` or `FAIL` for every check. `round_1_4.py` also saves its results and
three `/mat` pictures in `results/`, which stays off GitHub. Look at the pictures: the tool cannot judge them.

Good to know:

- **A pass is a good sign, not proof.** The pretend Discord only knows what is written in `pretend_discord.py`.
  Tartarus still does the PC tests himself, so never tick them in `docs/MANUAL_TESTS.md` because of these tools.
- They are separate from the automated tests: `uv run python -m pytest` does not run them.
- They change two internal addresses of discord.py (see `redirect` in `pretend_discord.py`). If they stop
  working after a discord.py upgrade, look there first.
