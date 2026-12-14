"""Where a future engine picks a move. Leave this alone until the rules work."""

from __future__ import annotations

from engine.board import Board
from engine.todo import unfinished
from engine.types import Move


def choose_move(board: Board) -> Move:
    """Return the move you want the side to move to play.

    Do not change `board`. The website copies the position before it calls
    you, then plays whatever you return through the normal rules.
    """
    unfinished("choose_move", "search the legal moves and return the one you want to play.")
