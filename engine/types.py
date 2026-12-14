"""Pieces, colors, and moves. No rules live here."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from engine.geometry import parse_square, square_name


class Color(str, Enum):
    WHITE = "w"
    BLACK = "b"

    @property
    def opposite(self) -> Color:
        return Color.BLACK if self is Color.WHITE else Color.WHITE

    @property
    def name_title(self) -> str:
        return "White" if self is Color.WHITE else "Black"


class PieceType(str, Enum):
    PAWN = "p"
    KNIGHT = "n"
    BISHOP = "b"
    ROOK = "r"
    QUEEN = "q"
    KING = "k"


@dataclass(frozen=True)
class Piece:
    color: Color
    type: PieceType

    def fen(self) -> str:
        letter = self.type.value
        return letter.upper() if self.color is Color.WHITE else letter


@dataclass(frozen=True)
class Move:
    """One move, in the form the tests and the website both expect.

    from_square and to_square are indexes from engine.geometry.
    promotion is the piece a pawn becomes, or None for every other move.
    Castling and en passant are ordinary from/to moves. apply_move can
    tell them apart from the position: a king that moves two files is
    castling, and a pawn that lands on board.en_passant is en passant.
    """

    from_square: int
    to_square: int
    promotion: PieceType | None = None

    def uci(self) -> str:
        text = square_name(self.from_square) + square_name(self.to_square)
        if self.promotion is not None:
            text += self.promotion.value
        return text

    @staticmethod
    def from_uci(uci: str) -> Move:
        if len(uci) not in (4, 5):
            raise ValueError(f"bad move: {uci!r}")
        promotion = PieceType(uci[4]) if len(uci) == 5 else None
        return Move(parse_square(uci[0:2]), parse_square(uci[2:4]), promotion)
