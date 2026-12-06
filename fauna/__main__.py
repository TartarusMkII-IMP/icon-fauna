"""Starts Fauna. Run it from the project folder with:  python -m fauna

For now (Step 0) this only checks that the settings file config.toml exists.
If it is missing, it explains what to do in plain words and stops.
Connecting to Discord is added in a later step.
"""

import sys
from pathlib import Path

# The project folder is the folder that holds the `fauna` folder.
# We look for config.toml there, so it works no matter where you start the command from.
PROJECT_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = PROJECT_DIR / "config.toml"

# The message shown when config.toml is missing. Kept here as one block so it is easy to read.
MISSING_CONFIG_MESSAGE = f"""\
Fauna cannot start: the settings file is missing.

She looked for it here:
  {CONFIG_PATH}

To fix this:
  1. Make a copy of config.example.toml in the same folder.
  2. Name the copy config.toml
  3. Open config.toml and replace PASTE_TOKEN_HERE with the bot token.

config.toml is never uploaded to GitHub, so the token stays on this computer.
"""


def main() -> int:
    """Check the settings file and return an exit code (0 means fine, 1 means a problem)."""
    if not CONFIG_PATH.exists():
        # Print to the error stream so it shows up clearly, then stop with code 1.
        print(MISSING_CONFIG_MESSAGE, file=sys.stderr)
        return 1

    # Later steps load the settings and connect to Discord here.
    print("config.toml found. Fauna's Discord connection is not built yet (coming in Step 2).")
    return 0


# This runs only when you start Fauna with `python -m fauna`, not when tests import this file.
if __name__ == "__main__":
    sys.exit(main())
