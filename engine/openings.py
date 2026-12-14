"""Opening names for positions, from the Lichess opening tables.

The book is a map of a position to the name of the line that ends there.
Clocks are ignored, so the same position matches however long the game has gone.
"""

from __future__ import annotations

import json
from pathlib import Path

_BOOK: dict[str, str] = json.loads(
    (Path(__file__).parent / "data" / "openings.json").read_text()
)


def position_key(fen: str) -> str:
    """The part of a FEN that identifies the position, without the clocks."""
    return " ".join(fen.split()[:4])


def opening_name(fens: list[str]) -> str | None:
    """The name of the latest position in `fens` that is a known opening.

    Pass the game from the start through the current position. A move that
    leaves the book keeps the last name that matched.
    """
    found = None
    for fen in fens:
        name = _BOOK.get(position_key(fen))
        if name:
            found = name
    return found
