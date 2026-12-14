"""The position: which piece is on which square, and the extra FEN fields.

Nothing in this file decides whether a move is legal.
"""

from __future__ import annotations

from engine.geometry import parse_square, square_name
from engine.types import Color, Piece, PieceType

START_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"


class Board:
    def __init__(self) -> None:
        self.squares: list[Piece | None] = [None] * 64
        self.turn: Color = Color.WHITE
        self.castling: set[str] = set("KQkq")
        self.en_passant: int | None = None
        self.halfmove_clock: int = 0
        self.fullmove_number: int = 1

    @classmethod
    def start(cls) -> Board:
        return cls.from_fen(START_FEN)

    @classmethod
    def empty(cls) -> Board:
        board = cls()
        board.castling = set()
        return board

    def piece_at(self, square: int) -> Piece | None:
        return self.squares[square]

    def place(self, square: int, piece: Piece | None) -> None:
        self.squares[square] = piece

    def move_piece(self, from_square: int, to_square: int) -> Piece | None:
        """Slide the piece on from_square onto to_square. Return what was captured.

        Does not understand castling, en passant, promotion, clocks, or rights.
        Those stay in apply_move.
        """
        captured = self.squares[to_square]
        self.squares[to_square] = self.squares[from_square]
        self.squares[from_square] = None
        return captured

    def find_king(self, color: Color) -> int:
        for square, piece in enumerate(self.squares):
            if piece is not None and piece.color is color and piece.type is PieceType.KING:
                return square
        raise ValueError(f"no {color.name_title.lower()} king on the board")

    def copy(self) -> Board:
        """A separate position you can experiment on, then throw away."""
        clone = Board.empty()
        clone.squares = list(self.squares)
        clone.turn = self.turn
        clone.castling = set(self.castling)
        clone.en_passant = self.en_passant
        clone.halfmove_clock = self.halfmove_clock
        clone.fullmove_number = self.fullmove_number
        return clone

    def pretty(self) -> str:
        """An ASCII board, rank 8 at the top, for print debugging."""
        rows: list[str] = []
        for rank in range(7, -1, -1):
            cells = []
            for file in range(8):
                piece = self.squares[rank * 8 + file]
                cells.append(piece.fen() if piece else ".")
            rows.append(f"{rank + 1} " + " ".join(cells))
        rows.append("  a b c d e f g h")
        rows.append(self.to_fen())
        return "\n".join(rows)

    def __str__(self) -> str:
        return self.pretty()

    def to_fen(self) -> str:
        ranks: list[str] = []
        for rank in range(7, -1, -1):
            empty = 0
            row = ""
            for file in range(8):
                piece = self.squares[rank * 8 + file]
                if piece is None:
                    empty += 1
                    continue
                if empty:
                    row += str(empty)
                    empty = 0
                row += piece.fen()
            if empty:
                row += str(empty)
            ranks.append(row)
        castling = "".join(flag for flag in "KQkq" if flag in self.castling) or "-"
        en_passant = "-" if self.en_passant is None else square_name(self.en_passant)
        turn = self.turn.value
        return f"{'/'.join(ranks)} {turn} {castling} {en_passant} {self.halfmove_clock} {self.fullmove_number}"

    @classmethod
    def from_fen(cls, fen: str) -> Board:
        fields = fen.split()
        if len(fields) != 6:
            raise ValueError("FEN needs 6 fields: placement, turn, castling, en passant, halfmove, fullmove")
        placement, turn, castling, en_passant, halfmove, fullmove = fields
        ranks = placement.split("/")
        if len(ranks) != 8:
            raise ValueError("FEN board needs 8 ranks")

        board = cls.empty()
        for rank_from_top, rank in enumerate(ranks):
            file = 0
            for char in rank:
                if char.isdigit():
                    file += int(char)
                    continue
                try:
                    kind = PieceType(char.lower())
                except ValueError as exc:
                    raise ValueError(f"bad FEN piece: {char!r}") from exc
                if file > 7:
                    raise ValueError("FEN rank has more than 8 squares")
                color = Color.WHITE if char.isupper() else Color.BLACK
                square = (7 - rank_from_top) * 8 + file
                board.squares[square] = Piece(color, kind)
                file += 1
            if file != 8:
                raise ValueError("FEN rank is not 8 squares")

        if turn not in ("w", "b"):
            raise ValueError("FEN turn must be w or b")
        board.turn = Color.WHITE if turn == "w" else Color.BLACK

        if castling != "-":
            if any(flag not in "KQkq" for flag in castling):
                raise ValueError("FEN castling must use K, Q, k, q, or -")
            board.castling = set(castling)

        board.en_passant = None if en_passant == "-" else parse_square(en_passant)
        try:
            board.halfmove_clock = int(halfmove)
            board.fullmove_number = int(fullmove)
        except ValueError as exc:
            raise ValueError("FEN clocks must be integers") from exc
        return board

