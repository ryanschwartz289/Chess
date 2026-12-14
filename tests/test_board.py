"""The board, FEN, and square math. These should pass before you write any rules."""

from engine.board import START_FEN, Board
from engine.geometry import offset, parse_square, ray, square_name
from engine.types import Color

SAMPLES = [
    START_FEN,
    "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1",
    "r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1",
    "8/8/8/8/8/8/8/8 w - - 0 1",
    "k7/8/1Q6/8/8/8/8/7K b - - 12 40",
]


def test_fen_roundtrip():
    for fen in SAMPLES:
        assert Board.from_fen(fen).to_fen() == fen


def test_starting_layout():
    board = Board.start()
    assert board.piece_at(parse_square("e1")).fen() == "K"
    assert board.piece_at(parse_square("e8")).fen() == "k"
    assert board.piece_at(parse_square("a2")).fen() == "P"
    assert board.piece_at(parse_square("h7")).fen() == "p"
    assert board.piece_at(parse_square("b1")).fen() == "N"
    assert board.piece_at(parse_square("e4")) is None
    assert board.turn is Color.WHITE
    assert board.castling == set("KQkq")
    assert board.en_passant is None
    assert sum(piece is not None for piece in board.squares) == 32


def test_square_names():
    assert square_name(0) == "a1"
    assert square_name(7) == "h1"
    assert square_name(63) == "h8"
    assert parse_square("e4") == 28
    assert square_name(parse_square("e4")) == "e4"


def test_offset_does_not_wrap_off_the_board():
    assert offset(parse_square("h1"), 1, 0) is None
    assert offset(parse_square("a4"), -1, 0) is None
    assert offset(parse_square("e4"), 1, 1) == parse_square("f5")
    assert offset(parse_square("e8"), 0, 1) is None


def test_ray_walks_to_the_edge():
    assert ray(parse_square("a1"), 1, 1) == [
        parse_square(name) for name in ["b2", "c3", "d4", "e5", "f6", "g7", "h8"]
    ]


def test_copy_is_independent():
    board = Board.start()
    clone = board.copy()
    clone.place(parse_square("e4"), clone.piece_at(parse_square("e2")))
    clone.place(parse_square("e2"), None)
    assert board.piece_at(parse_square("e2")) is not None
    assert board.piece_at(parse_square("e4")) is None


def test_bad_fen_is_rejected():
    try:
        Board.from_fen("not a fen")
    except ValueError:
        return
    raise AssertionError("expected ValueError")
