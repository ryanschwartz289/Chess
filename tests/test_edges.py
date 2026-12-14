"""Edge cases the shorter tests do not pin down.

Positions were checked against a separate rules implementation. Counts such as
48 and 14 are the standard perft numbers for those positions: the number of
legal moves, not a search.
"""

from engine.board import Board
from engine.geometry import parse_square
from engine.rules import apply_move, is_attacked, is_checkmate, is_in_check, is_stalemate
from engine.types import Color, Move

from tests.helpers import call, legal_ucis, pseudo_targets, pseudo_ucis


def _play(fen: str, uci: str) -> Board:
    board = Board.from_fen(fen)
    call(apply_move, board, Move.from_uci(uci))
    return board


# --- how pieces travel, still ignoring check ---


def test_knight_does_not_wrap_around_the_edge():
    corner = Board.from_fen("8/8/8/8/N7/8/8/8 w - - 0 1")
    assert pseudo_targets(corner, "a4") == {"b6", "c5", "c3", "b2"}

    edge = Board.from_fen("7N/8/8/8/8/8/8/8 w - - 0 1")
    assert pseudo_targets(edge, "h8") == {"f7", "g6"}


def test_pawn_on_the_a_file_does_not_capture_off_the_board():
    board = Board.from_fen("8/8/8/8/8/1p6/P7/8 w - - 0 1")
    assert pseudo_targets(board, "a2") == {"a3", "a4", "b3"}


def test_pawn_does_not_capture_a_friendly_piece():
    board = Board.from_fen("8/8/8/8/8/3P1P2/4P3/8 w - - 0 1")
    assert pseudo_targets(board, "e2") == {"e3", "e4"}


def test_black_pawn_captures_toward_white():
    board = Board.from_fen("8/8/8/4p3/3P1P2/8/8/8 b - - 0 1")
    assert pseudo_targets(board, "e5") == {"d4", "e4", "f4"}


def test_rook_stops_on_the_first_enemy_and_does_not_continue():
    board = Board.from_fen("8/8/p7/8/p7/8/8/R7 w - - 0 1")
    assert pseudo_targets(board, "a1") == {
        "a2", "a3", "a4",
        "b1", "c1", "d1", "e1", "f1", "g1", "h1",
    }


def test_black_promotion_is_four_moves_for_a_push_and_a_capture():
    board = Board.from_fen("4k3/8/8/8/8/8/4p3/3N4 b - - 0 1")
    assert pseudo_ucis(board, "e2") == {
        "e2e1q", "e2e1r", "e2e1b", "e2e1n",
        "e2d1q", "e2d1r", "e2d1b", "e2d1n",
    }


def test_pseudo_legal_moves_ignore_whose_turn_it_is():
    board = Board.from_fen("8/8/8/8/8/8/8/n6K w - - 0 1")
    assert pseudo_targets(board, "a1") == {"b3", "c2"}
    assert legal_ucis(board, "a1") == set()


def test_castling_is_not_a_two_square_king_step_from_the_wrong_square():
    board = Board.from_fen("8/8/8/8/8/8/4K3/R6R w K - 0 1")
    assert "e2g2" not in legal_ucis(board)
    assert "e2c2" not in legal_ucis(board)


def test_cannot_castle_when_the_rook_has_left_its_corner():
    board = Board.from_fen("8/8/8/8/8/8/7R/4K3 w K - 0 1")
    assert "e1g1" not in legal_ucis(board)


# --- attacks and check ---


def test_queen_does_not_attack_past_a_friendly_piece():
    board = Board.from_fen("8/8/8/3P4/3Q4/8/8/8 w - - 0 1")
    assert call(is_attacked, board, parse_square("d5"), Color.WHITE)
    assert not call(is_attacked, board, parse_square("d6"), Color.WHITE)


def test_bishop_and_pawn_checks():
    bishop = Board.from_fen("4k3/8/8/8/B7/8/8/4K3 b - - 0 1")
    assert call(is_in_check, bishop, Color.BLACK) is True

    pawn = Board.from_fen("8/8/5k2/4P3/8/8/8/4K3 b - - 0 1")
    assert call(is_in_check, pawn, Color.BLACK) is True
    assert call(is_in_check, pawn, Color.WHITE) is False


def test_king_cannot_capture_a_protected_pawn():
    board = Board.from_fen("8/8/6p1/5p2/4K3/8/8/8 w - - 0 1")
    assert "e4f5" not in legal_ucis(board)


def test_kings_cannot_step_onto_each_others_empty_neighbors():
    board = Board.from_fen("8/8/8/4k3/4K3/8/8/8 w - - 0 1")
    moves = legal_ucis(board)
    assert moves == {"e4d3", "e4e3", "e4e5", "e4f3"}


def test_a_rook_can_slide_along_the_line_it_is_pinned_on():
    board = Board.from_fen("4k3/8/8/8/4r3/8/8/4R2K b - - 0 1")
    assert legal_ucis(board, "e4") == {"e4e1", "e4e2", "e4e3", "e4e5", "e4e6", "e4e7"}


def test_a_pinned_pawn_can_move_along_the_pin_but_cannot_capture_off_it():
    board = Board.from_fen("4k3/4p3/3P1P2/8/8/8/8/4R2K b - - 0 1")
    assert legal_ucis(board, "e7") == {"e7e5", "e7e6"}


def test_double_check_can_only_be_escaped_by_the_king():
    board = Board.from_fen("R3k3/8/3N4/8/8/8/8/4K3 b - - 0 1")
    assert call(is_in_check, board, Color.BLACK) is True
    assert legal_ucis(board) == {"e8d7", "e8e7"}
    assert call(is_checkmate, board, Color.BLACK) is False


def test_check_can_be_blocked_or_the_checker_captured():
    blocked = Board.from_fen("4k3/r7/8/8/8/8/8/4R2K b - - 0 1")
    assert legal_ucis(blocked) == {"a7e7", "e8d7", "e8d8", "e8f7", "e8f8"}
    assert call(is_checkmate, blocked, Color.BLACK) is False

    captured = Board.from_fen("4k3/8/1n6/8/B7/8/8/4K3 b - - 0 1")
    assert "b6a4" in legal_ucis(captured)
    assert call(is_checkmate, captured, Color.BLACK) is False


def test_en_passant_is_illegal_when_it_opens_a_line_onto_your_king():
    board = Board.from_fen("7k/8/8/KPpr4/8/8/8/8 w - c6 0 2")
    moves = legal_ucis(board)
    assert "b5c6" not in moves
    assert "b5b6" in moves


def test_promotion_that_does_not_answer_check_is_illegal():
    board = Board.from_fen("4q3/3P4/8/8/8/8/8/4K3 w - - 0 1")
    moves = legal_ucis(board)
    assert {"d7e8q", "d7e8r", "d7e8b", "d7e8n"} <= moves
    assert "d7d8q" not in moves


def test_the_side_that_is_not_to_move_is_not_the_one_in_checkmate():
    board = Board.from_fen("r1bqkb1r/pppp1Qpp/2n2n2/4p3/2B1P3/8/PPPP1PPP/RNB1K1NR b KQkq - 0 4")
    assert call(is_checkmate, board, Color.BLACK) is True
    assert call(is_in_check, board, Color.WHITE) is False
    assert call(is_checkmate, board, Color.WHITE) is False


# --- castling squares ---


def test_queenside_castle_is_legal_when_only_the_b_file_square_is_attacked():
    # The king crosses d1 and lands on c1. b1 is the rook's square, and it may be attacked.
    board = Board.from_fen("1r6/8/8/8/8/8/8/R3K3 w Q - 0 1")
    assert "e1c1" in legal_ucis(board)


def test_kingside_castle_is_illegal_when_the_landing_square_is_attacked():
    board = Board.from_fen("6r1/8/8/8/8/8/8/4K2R w K - 0 1")
    moves = legal_ucis(board)
    assert "e1g1" not in moves
    assert "e1f1" in moves


def test_queenside_castle_is_illegal_when_the_king_crosses_an_attacked_square():
    board = Board.from_fen("3r4/8/8/8/8/8/8/R3K3 w Q - 0 1")
    moves = legal_ucis(board)
    assert "e1c1" not in moves
    assert "e1d1" not in moves


def test_black_can_castle_either_side():
    board = Board.from_fen("r3k2r/8/8/8/8/8/8/4K3 b kq - 0 1")
    moves = legal_ucis(board)
    assert "e8g8" in moves
    assert "e8c8" in moves


def test_promotions_on_both_edge_files():
    queenside = Board.from_fen("2k5/P7/8/8/8/8/8/4K3 w - - 0 1")
    assert legal_ucis(queenside, "a7") == {"a7a8q", "a7a8r", "a7a8b", "a7a8n"}

    kingside = Board.from_fen("k7/7P/8/8/8/8/8/4K3 w - - 0 1")
    assert {"h7h8q", "h7h8r", "h7h8b", "h7h8n"} <= legal_ucis(kingside)


def test_black_en_passant():
    board = Board.from_fen("8/8/8/8/3Pp3/8/8/4K2k b - d3 0 1")
    assert "e4d3" in legal_ucis(board, "e4")
    assert "e4d4" not in legal_ucis(board, "e4")


# --- playing the move ---


def test_a_short_game_keeps_clocks_and_castling_rights():
    board = Board.start()
    for uci in ("e2e4", "e7e5", "g1f3", "b8c6"):
        call(apply_move, board, Move.from_uci(uci))
    assert board.to_fen() == "r1bqkbnr/pppp1ppp/2n5/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 2 3"


def test_black_queenside_castle():
    board = _play("r3k2r/8/8/8/8/8/8/R3K2R b KQkq - 0 1", "e8c8")
    assert board.to_fen() == "2kr3r/8/8/8/8/8/8/R3K2R w KQ - 1 2"


def test_black_en_passant_removes_the_white_pawn():
    board = _play("8/8/8/8/3Pp3/8/8/4K2k b - d3 0 1", "e4d3")
    assert board.to_fen() == "8/8/8/8/8/3p4/8/4K2k w - - 0 2"


def test_black_promotion_and_both_minor_promotions():
    board = _play("4k3/8/8/8/8/8/4p3/5K2 b - - 0 1", "e2e1q")
    assert board.to_fen() == "4k3/8/8/8/8/8/8/4qK2 w - - 0 2"

    assert _play("7k/4P3/8/8/8/8/8/4K3 w - - 0 1", "e7e8b").piece_at(parse_square("e8")).fen() == "B"
    assert _play("7k/4P3/8/8/8/8/8/4K3 w - - 0 1", "e7e8r").piece_at(parse_square("e8")).fen() == "R"


def test_promotion_capture():
    board = _play("5n1k/4P3/8/8/8/8/8/4K3 w - - 3 7", "e7f8q")
    assert board.to_fen() == "5Q1k/8/8/8/8/8/8/4K3 b - - 0 7"


def test_capturing_each_home_rook_drops_only_that_right():
    board = _play("7r/8/8/8/8/8/7R/4K3 w k - 0 1", "h2h8")
    assert board.to_fen() == "7R/8/8/8/8/8/8/4K3 b - - 0 1"

    board = _play("r3k2r/8/8/8/8/8/8/4K3 b kq - 0 1", "a8a7")
    assert board.to_fen() == "4k2r/r7/8/8/8/8/8/4K3 w k - 1 2"


def test_a_rook_that_is_not_on_its_home_square_keeps_the_other_right():
    board = _play("8/8/8/8/8/8/8/1R2K2R w K - 0 1", "b1b2")
    assert board.to_fen() == "8/8/8/8/8/8/1R6/4K2R b K - 1 1"


def test_moving_the_black_king_drops_both_rights_without_changing_the_move_number_early():
    board = _play("r3k2r/8/8/8/8/8/8/4K3 b kq - 0 1", "e8e7")
    assert board.to_fen() == "r6r/4k3/8/8/8/8/8/4K3 w - - 1 2"

    board = _play("4k3/8/8/8/8/8/8/4K3 w - - 5 9", "e1e2")
    assert board.to_fen() == "4k3/8/8/8/8/8/4K3/8 b - - 6 9"


# --- the game is over, or it is not ---


def test_smothered_mate():
    board = Board.from_fen("6rk/5Npp/8/8/8/8/8/7K b - - 0 1")
    assert call(is_in_check, board, Color.BLACK) is True
    assert call(is_checkmate, board, Color.BLACK) is True
    assert call(is_stalemate, board, Color.BLACK) is False


def test_stalemate_with_the_king_on_the_a_file():
    board = Board.from_fen("k7/2Q5/8/8/8/8/8/7K b - - 0 1")
    assert call(is_in_check, board, Color.BLACK) is False
    assert call(is_stalemate, board, Color.BLACK) is True
    assert call(is_checkmate, board, Color.BLACK) is False


def test_known_positions_have_the_standard_number_of_legal_moves():
    # These counts are perft(1) for three positions used to test move generation.
    kiwipete = "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1"
    middlegame = "8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1"
    promotions = "rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ - 1 8"
    assert len(legal_ucis(Board.from_fen(kiwipete))) == 48
    assert len(legal_ucis(Board.from_fen(middlegame))) == 14
    assert len(legal_ucis(Board.from_fen(promotions))) == 44
