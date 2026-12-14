"""Making a move actually change the board. Implement apply_move."""

from engine.board import Board
from engine.geometry import parse_square
from engine.types import Color, Move, PieceType

from tests.helpers import call
from engine.rules import apply_move


def _move(uci: str) -> Move:
    return Move.from_uci(uci)


def test_double_pawn_push_sets_en_passant_and_switches_turn():
    board = Board.start()
    call(apply_move, board, _move("e2e4"))
    assert board.to_fen() == "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1"


def test_black_move_increments_the_fullmove_number():
    board = Board.from_fen("rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1")
    call(apply_move, board, _move("e7e5"))
    assert board.turn is Color.WHITE
    assert board.fullmove_number == 2
    assert board.en_passant == parse_square("e6")
    assert board.halfmove_clock == 0


def test_knight_move_increments_the_halfmove_clock_and_clears_en_passant():
    board = Board.from_fen("rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1")
    call(apply_move, board, _move("b8c6"))
    assert board.piece_at(parse_square("c6")).type is PieceType.KNIGHT
    assert board.piece_at(parse_square("b8")) is None
    assert board.en_passant is None
    assert board.halfmove_clock == 1
    assert board.fullmove_number == 2


def test_capture_removes_the_piece_and_resets_the_clock():
    board = Board.from_fen("8/8/8/3p4/4P3/8/8/4K2k w - - 4 10")
    call(apply_move, board, _move("e4d5"))
    assert board.to_fen() == "8/8/8/3P4/8/8/8/4K2k b - - 0 10"


def test_kingside_castle_moves_the_rook():
    board = Board.from_fen("r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1")
    call(apply_move, board, _move("e1g1"))
    assert board.to_fen() == "r3k2r/8/8/8/8/8/8/R4RK1 b kq - 1 1"


def test_queenside_castle_moves_the_rook():
    board = Board.from_fen("r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1")
    call(apply_move, board, _move("e1c1"))
    assert board.to_fen() == "r3k2r/8/8/8/8/8/8/2KR3R b kq - 1 1"


def test_black_kingside_castle():
    board = Board.from_fen("r3k2r/8/8/8/8/8/8/R3K2R b KQkq - 0 1")
    call(apply_move, board, _move("e8g8"))
    assert board.to_fen() == "r4rk1/8/8/8/8/8/8/R3K2R w KQ - 1 2"


def test_moving_the_king_or_rook_drops_castling_rights():
    board = Board.from_fen("r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1")
    call(apply_move, board, _move("h1h2"))
    assert board.to_fen() == "r3k2r/8/8/8/8/8/7R/R3K3 b Qkq - 1 1"

    board = Board.from_fen("r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1")
    call(apply_move, board, _move("e1e2"))
    assert board.to_fen() == "r3k2r/8/8/8/8/8/4K3/R6R b kq - 1 1"


def test_capturing_a_rook_on_its_home_square_drops_that_right():
    board = Board.from_fen("8/8/8/8/8/8/r7/R3K3 b Q - 0 1")
    call(apply_move, board, _move("a2a1"))
    assert "Q" not in board.castling
    assert board.piece_at(parse_square("a1")).fen() == "r"
    assert board.halfmove_clock == 0


def test_en_passant_removes_the_pawn_that_was_passed():
    board = Board.from_fen("rnbqkbnr/ppp1pppp/8/3pP3/8/8/PPPP1PPP/RNBQKBNR w KQkq d6 0 3")
    call(apply_move, board, _move("e5d6"))
    assert board.to_fen() == "rnbqkbnr/ppp1pppp/3P4/8/8/8/PPPP1PPP/RNBQKBNR b KQkq - 0 3"


def test_promotion_replaces_the_pawn():
    board = Board.from_fen("7k/4P3/8/8/8/8/8/4K3 w - - 0 1")
    call(apply_move, board, _move("e7e8q"))
    assert board.to_fen() == "4Q2k/8/8/8/8/8/8/4K3 b - - 0 1"

    board = Board.from_fen("7k/4P3/8/8/8/8/8/4K3 w - - 0 1")
    call(apply_move, board, _move("e7e8n"))
    assert board.piece_at(parse_square("e8")).fen() == "N"
