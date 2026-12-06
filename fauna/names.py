"""Item names from data/materials.csv.

The price data only has tickers (like RAT), so the readable names players know (like Basic Rations)
come from materials.csv, which Tartarus owns. This module reads that file by its column names and
looks names up. It never makes up a name: an unknown ticker is shown as the bare ticker.
"""

import csv
from dataclasses import dataclass
from pathlib import Path

# The exact columns materials.csv must have, in any order.
REQUIRED_COLUMNS = {"ticker", "fio_name", "readable_name", "category"}


@dataclass(frozen=True)
class Material:
    """One row of materials.csv: everything we know about one item."""

    ticker: str          # e.g. "RAT" (the lookup key)
    fio_name: str        # FIO's internal name, e.g. "rations" (kept exactly as written)
    readable_name: str   # the in-game name, e.g. "Basic Rations"
    category: str        # e.g. "Consumables (Basic)"


class MaterialsFileError(Exception):
    """Raised when materials.csv is missing, empty or has the wrong columns.

    The rule for these cases is: stop and ask Tartarus for a correct file. Never guess names.
    """


def load_materials(path: Path) -> dict[str, Material]:
    """Read materials.csv and return a lookup table from ticker (in capitals) to Material.

    Raises MaterialsFileError with a plain explanation if the file cannot be used.
    """
    if not path.exists():
        raise MaterialsFileError(
            f"The item name list is missing. Fauna looked for it here:\n  {path}\n"
            "Please put materials.csv back in the data folder."
        )

    # "utf-8-sig" also copes with the invisible marker some spreadsheet programs add at the start.
    with open(path, newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        columns = set(reader.fieldnames or [])
        if columns != REQUIRED_COLUMNS:
            raise MaterialsFileError(
                "materials.csv does not have the expected columns.\n"
                f"  Expected exactly: {', '.join(sorted(REQUIRED_COLUMNS))}\n"
                f"  Found: {', '.join(sorted(columns)) or 'nothing'}\n"
                "Please check the header row (the first line) of the file."
            )
        materials = {}
        for row in reader:
            ticker = (row["ticker"] or "").strip().upper()
            if not ticker:
                continue  # skip blank lines
            materials[ticker] = Material(
                ticker=ticker,
                fio_name=(row["fio_name"] or "").strip(),
                readable_name=(row["readable_name"] or "").strip(),
                category=(row["category"] or "").strip(),
            )

    if not materials:
        raise MaterialsFileError("materials.csv has a header row but no items in it.")
    return materials


def display_name(materials: dict[str, Material], ticker: str) -> str:
    """Return the readable name for a ticker, or the bare ticker if it is not in the list.

    Example: "rat" -> "Basic Rations"; an unlisted "XYZ" -> "XYZ".
    """
    ticker = ticker.strip().upper()
    material = materials.get(ticker)
    if material and material.readable_name:
        return material.readable_name
    return ticker
