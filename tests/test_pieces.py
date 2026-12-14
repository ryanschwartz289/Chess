"""How pieces travel, ignoring check. Implement pseudo_legal_moves."""

from engine.board import Board
from engine.geometry import parse_square

from tests.helpers import call, pseudo_targets
from engine.rules import pseudo_legal_moves


def test_white_pawn_opening_push():
    assert pseudo_targets(Board.start(), "e2") == {"e3", "e4"}


def test_black_pawn_opening_push_even_when_it_is_white_to_move():
    board = Board.from_fen("8/3p4/8/8/8/8/8/8 w - - 0 1")
    assert pseudo_targets(board, "d7") == {"d6", "d5"}


def test_pawn_double_push_only_from_the_starting_rank():
    board = Board.from_fen("8/8/8/8/8/4P3/8/8 w - - 0 1")
    assert pseudo_targets(board, "e3") == {"e4"}


def test_pawn_blocked_by_a_piece_directly_ahead():
    board = Board.from_fen("8/8/8/8/8/4p3/4P3/8 w - - 0 1")
    assert pseudo_targets(board, "e2") == set()


def test_pawn_can_step_once_when_the_double_push_is_blocked():
    board = Board.from_fen("8/8/8/8/4p3/8/4P3/8 w - - 0 1")
    assert pseudo_targets(board, "e2") == {"e3"}


def test_pawn_captures_diagonally_and_not_forward():
    board = Board.from_fen("8/8/8/8/8/3p1p2/4P3/8 w - - 0 1")
    assert pseudo_targets(board, "e2") == {"e3", "e4", "d3", "f3"}


def test_empty_square_has_no_moves():
    assert call(pseudo_legal_moves, Board.start(), parse_square("e4")) == []


def test_starting_back_rank_is_boxed_in():
    board = Board.start()
    for square in ["a1", "c1", "d1", "e1", "f1", "h1"]:
        assert pseudo_targets(board, square) == set()
    assert pseudo_targets(board, "b1") == {"a3", "c3"}
    assert pseudo_targets(board, "g1") == {"f3", "h3"}


def test_knight_in_the_corner_and_in_the_center():
    corner = Board.from_fen("8/8/8/8/8/8/8/N7 w - - 0 1")
    assert pseudo_targets(corner, "a1") == {"b3", "c2"}

    center = Board.from_fen("8/8/8/8/3N4/8/8/8 w - - 0 1")
    assert pseudo_targets(center, "d4") == {"c6", "e6", "b5", "f5", "b3", "f3", "c2", "e2"}


def test_knight_captures_enemies_and_not_friends():
    board = Board.from_fen("8/8/8/8/8/8/3p4/1N6 w - - 0 1")
    assert pseudo_targets(board, "b1") == {"a3", "c3", "d2"}

    blocked = Board.from_fen("8/8/8/8/8/8/3P4/1N6 w - - 0 1")
    assert pseudo_targets(blocked, "b1") == {"a3", "c3"}


def test_bishop_slides_captures_and_stops():
    empty = Board.from_fen("8/8/8/8/3B4/8/8/8 w - - 0 1")
    assert pseudo_targets(empty, "d4") == {
        "e5", "f6", "g7", "h8",
        "c5", "b6", "a7",
        "e3", "f2", "g1",
        "c3", "b2", "a1",
    }

    blocked = Board.from_fen("8/8/8/8/8/2P5/8/B7 w - - 0 1")
    assert pseudo_targets(blocked, "a1") == {"b2"}

    capture = Board.from_fen("8/8/8/8/8/2p5/8/B7 w - - 0 1")
    assert pseudo_targets(capture, "a1") == {"b2", "c3"}


def test_rook_slides_along_ranks_and_files():
    board = Board.from_fen("8/8/8/8/3R4/8/8/8 w - - 0 1")
    assert pseudo_targets(board, "d4") == {
        "d1", "d2", "d3", "d5", "d6", "d7", "d8",
        "a4", "b4", "c4", "e4", "f4", "g4", "h4",
    }


def test_rook_does_not_jump():
    board = Board.from_fen("8/8/8/8/8/8/P7/R7 w - - 0 1")
    assert pseudo_targets(board, "a1") == {"b1", "c1", "d1", "e1", "f1", "g1", "h1"}


def test_queen_is_rook_plus_bishop():
    board = Board.from_fen("8/8/8/8/3Q4/8/8/8 w - - 0 1")
    assert pseudo_targets(board, "d4") == {
        "d1", "d2", "d3", "d5", "d6", "d7", "d8",
        "a4", "b4", "c4", "e4", "f4", "g4", "h4",
        "e5", "f6", "g7", "h8",
        "c5", "b6", "a7",
        "e3", "f2", "g1",
        "c3", "b2", "a1",
    }


def test_king_moves_one_square_and_not_off_the_board():
    center = Board.from_fen("8/8/8/8/3K4/8/8/8 w - - 0 1")
    assert pseudo_targets(center, "d4") == {"c3", "c4", "c5", "d3", "d5", "e3", "e4", "e5"}

    corner = Board.from_fen("8/8/8/8/8/8/8/K7 w - - 0 1")
    assert pseudo_targets(corner, "a1") == {"a2", "b1", "b2"}
