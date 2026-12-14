"""Attacks, check, and moves that would leave the king in check."""

from engine.board import Board
from engine.geometry import parse_square
from engine.rules import is_attacked, is_in_check, legal_moves
from engine.types import Color
from tests.helpers import call, legal_ucis, pseudo_targets


def test_pawns_attack_diagonally_forward():
    white = Board.from_fen("8/8/8/8/4P3/8/8/8 w - - 0 1")
    assert call(is_attacked, white, parse_square("d5"), Color.WHITE)
    assert call(is_attacked, white, parse_square("f5"), Color.WHITE)
    assert not call(is_attacked, white, parse_square("e5"), Color.WHITE)
    assert not call(is_attacked, white, parse_square("d4"), Color.WHITE)

    black = Board.from_fen("8/8/8/4p3/8/8/8/8 w - - 0 1")
    assert call(is_attacked, black, parse_square("d4"), Color.BLACK)
    assert call(is_attacked, black, parse_square("f4"), Color.BLACK)
    assert not call(is_attacked, black, parse_square("e4"), Color.BLACK)


def test_rook_defends_the_piece_in_front_and_does_not_shoot_past_it():
    board = Board.from_fen("8/8/8/8/8/8/P7/R7 w - - 0 1")
    assert call(is_attacked, board, parse_square("a2"), Color.WHITE)
    assert not call(is_attacked, board, parse_square("a3"), Color.WHITE)


def test_knight_and_king_attacks():
    knight = Board.from_fen("8/8/8/8/3N4/8/8/8 w - - 0 1")
    assert call(is_attacked, knight, parse_square("e6"), Color.WHITE)
    assert not call(is_attacked, knight, parse_square("d5"), Color.WHITE)

    king = Board.from_fen("8/8/8/8/8/8/8/4K3 w - - 0 1")
    assert call(is_attacked, king, parse_square("d2"), Color.WHITE)
    assert not call(is_attacked, king, parse_square("d3"), Color.WHITE)


def test_starting_position_is_not_check():
    board = Board.start()
    assert call(is_in_check, board, Color.WHITE) is False
    assert call(is_in_check, board, Color.BLACK) is False


def test_knight_check():
    board = Board.from_fen("4k3/8/3N4/8/8/8/8/4K3 b - - 0 1")
    assert call(is_in_check, board, Color.BLACK) is True
    assert call(is_in_check, board, Color.WHITE) is False


def test_legal_moves_belong_to_the_side_to_move():
    assert legal_ucis(Board.start(), "e7") == set()


def test_pinned_bishop_has_physical_moves_but_no_legal_ones():
    board = Board.from_fen("4k3/8/4b3/8/8/8/8/4R2K b - - 0 1")
    assert pseudo_targets(
        board, "e6"
    ), "the bishop can travel; the pin is what removes the moves"
    assert call(legal_moves, board, parse_square("e6")) == []


def test_a_king_in_check_must_step_off_the_line():
    board = Board.from_fen("4k3/8/8/8/8/8/8/4R2K b - - 0 1")
    assert call(is_in_check, board, Color.BLACK) is True
    assert legal_ucis(board) == {"e8d8", "e8d7", "e8f8", "e8f7"}


def test_starting_position_has_twenty_legal_moves():
    moves = call(legal_moves, Board.start())
    assert len(moves) == 20
    assert len({move.uci() for move in moves}) == 20
