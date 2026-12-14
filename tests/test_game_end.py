"""Checkmate and stalemate."""

from engine.board import Board
from engine.rules import is_checkmate, is_in_check, is_stalemate, legal_moves
from engine.types import Color

from tests.helpers import call

# Scholar's mate, after 1. e4 e5 2. Qh5 Nc6 3. Bc4 Nf6 4. Qxf7#.
SCHOLARS_MATE = "r1bqkb1r/pppp1Qpp/2n2n2/4p3/2B1P3/8/PPPP1PPP/RNB1K1NR b KQkq - 0 4"
STALEMATE = "k7/8/1Q6/8/8/8/8/7K b - - 0 1"


def test_scholars_mate():
    board = Board.from_fen(SCHOLARS_MATE)
    assert call(is_in_check, board, Color.BLACK) is True
    assert call(is_checkmate, board, Color.BLACK) is True
    assert call(is_stalemate, board, Color.BLACK) is False
    assert call(legal_moves, board) == []


def test_capturing_an_unprotected_checking_queen_is_not_mate():
    board = Board.from_fen("k7/Q7/8/8/8/8/8/7K b - - 0 1")
    assert call(is_in_check, board, Color.BLACK) is True
    assert call(is_checkmate, board, Color.BLACK) is False
    assert "a8a7" in {move.uci() for move in call(legal_moves, board)}


def test_stalemate():
    board = Board.from_fen(STALEMATE)
    assert call(is_in_check, board, Color.BLACK) is False
    assert call(is_checkmate, board, Color.BLACK) is False
    assert call(is_stalemate, board, Color.BLACK) is True
    assert call(legal_moves, board) == []
