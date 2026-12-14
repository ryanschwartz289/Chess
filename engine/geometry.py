"""Square numbers and steps around the board.

This is coordinate math, not chess rules. A square is an int:

    a1 = 0, b1 = 1, ..., h1 = 7, a2 = 8, ..., h8 = 63

    file = square % 8     0 is the a-file
    rank = square // 8    0 is rank 1

White pawns increase the rank. Black pawns decrease it.
"""

FILES = "abcdefgh"
RANKS = "12345678"

# (file delta, rank delta). One step in that direction.
KNIGHT_DELTAS = (
    (1, 2),
    (2, 1),
    (2, -1),
    (1, -2),
    (-1, -2),
    (-2, -1),
    (-2, 1),
    (-1, 2),
)
BISHOP_DELTAS = ((1, 1), (1, -1), (-1, 1), (-1, -1))
ROOK_DELTAS = ((1, 0), (-1, 0), (0, 1), (0, -1))
KING_DELTAS = BISHOP_DELTAS + ROOK_DELTAS
QUEEN_DELTAS = KING_DELTAS


def file_of(square: int) -> int:
    return square % 8


def rank_of(square: int) -> int:
    return square // 8


def make_square(file: int, rank: int) -> int:
    return rank * 8 + file


def parse_square(name: str) -> int:
    name = name.strip().lower()
    if len(name) != 2 or name[0] not in FILES or name[1] not in RANKS:
        raise ValueError(f"bad square: {name!r}")
    return (ord(name[1]) - ord("1")) * 8 + (ord(name[0]) - ord("a"))


def square_name(square: int) -> str:
    if not 0 <= square < 64:
        raise ValueError(f"bad square index: {square}")
    return FILES[file_of(square)] + RANKS[rank_of(square)]


def offset(square: int, file_delta: int, rank_delta: int) -> int | None:
    """The square one step away, or None if that step leaves the board.

    Use this instead of adding a delta yourself. Adding 1 to h4 must not
    wrap around onto a5.
    """
    file = file_of(square) + file_delta
    rank = rank_of(square) + rank_delta
    if not (0 <= file < 8 and 0 <= rank < 8):
        return None
    return make_square(file, rank)


def ray(square: int, file_delta: int, rank_delta: int) -> list[int]:
    """Every square from `square` along a direction, nearest first, edge excluded.

    The list stops at the edge of the board. It does not look at pieces.
    Sliding pieces still need you to stop at the first piece you meet.
    """
    squares: list[int] = []
    current = square
    while True:
        nxt = offset(current, file_delta, rank_delta)
        if nxt is None:
            return squares
        squares.append(nxt)
        current = nxt
