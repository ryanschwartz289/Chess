"""Castling, en passant, and promotion. These come out of legal_moves."""

from engine.board import Board

from tests.helpers import legal_ucis


def test_both_castles_when_the_path_is_clear():
    board = Board.from_fen("r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1")
    moves = legal_ucis(board)
    assert "e1g1" in moves
    assert "e1c1" in moves


def test_missing_right_and_blocked_path():
    queenside_only = Board.from_fen("r3k2r/8/8/8/8/8/8/R3K2R w Q - 0 1")
    moves = legal_ucis(queenside_only)
    assert "e1c1" in moves
    assert "e1g1" not in moves

    blocked = Board.from_fen("r3k2r/8/8/8/8/8/8/R3K1NR w KQ - 0 1")
    moves = legal_ucis(blocked)
    assert "e1g1" not in moves
    assert "e1c1" in moves


def test_cannot_castle_out_of_check_or_through_check():
    in_check = Board.from_fen("4r3/8/8/8/8/8/8/R3K2R w KQ - 0 1")
    moves = legal_ucis(in_check)
    assert "e1g1" not in moves
    assert "e1c1" not in moves

    through = Board.from_fen("5r2/8/8/8/8/8/8/4K2R w K - 0 1")
    moves = legal_ucis(through)
    assert "e1g1" not in moves
    assert "e1f1" not in moves
    assert "e1e2" in moves


def test_en_passant_only_on_the_square_that_was_just_passed():
    ready = Board.from_fen("rnbqkbnr/ppp1pppp/8/3pP3/8/8/PPPP1PPP/RNBQKBNR w KQkq d6 0 3")
    assert "e5d6" in legal_ucis(ready, "e5")

    stale = Board.from_fen("rnbqkbnr/ppp1pppp/8/3pP3/8/8/PPPP1PPP/RNBQKBNR w KQkq - 0 3")
    assert "e5d6" not in legal_ucis(stale, "e5")


def test_promotion_is_four_moves():
    quiet = Board.from_fen("7k/4P3/8/8/8/8/8/4K3 w - - 0 1")
    assert legal_ucis(quiet, "e7") == {"e7e8q", "e7e8r", "e7e8b", "e7e8n"}

    capture = Board.from_fen("5n1k/4P3/8/8/8/8/8/4K3 w - - 0 1")
    assert legal_ucis(capture, "e7") == {
        "e7e8q", "e7e8r", "e7e8b", "e7e8n",
        "e7f8q", "e7f8r", "e7f8b", "e7f8n",
    }
