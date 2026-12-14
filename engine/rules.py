"""Chess rules.

The website and the tests call these functions:

- pseudo_legal_moves: where a piece can move, ignoring check
- legal_moves: those moves that do not leave the mover's own king in check
- apply_move: play a move and update the position's bookkeeping
- is_attacked, is_in_check, is_checkmate, is_stalemate

Every other function in this file is a helper for those. Square numbers, FEN,
and copying a position live in engine/geometry.py, engine/board.py, and
engine/types.py. A future engine belongs in engine/search.py and should call
legal_moves and apply_move rather than reimplementing the rules.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Literal

from engine import geometry as geo
from engine.board import Board, Color
from engine.todo import unfinished
from engine.types import Color, Move, Piece, PieceType


def pseudo_legal_moves(board: Board, square: int) -> list[Move]:
    """Every move the piece on `square` can physically make.

    Ignore whose turn it is. Ignore whether the move leaves your own king
    in check. Do not change `board`. Return [] if the square is empty.

    What each piece does:

    - A pawn moves one square forward, or two from its starting rank, and
        captures one square diagonally forward. White forward is +1 rank.
        Black forward is -1 rank. Pawns do not capture straight ahead.
    - A knight jumps in an L. Pieces in between do not matter.
    - A bishop slides diagonally until it hits a piece or the edge.
    - A rook slides along a rank or file the same way.
    - A queen slides like a bishop or a rook.
    - A king moves one square in any direction.

    Stop a slide on the first piece. Include that square when the piece is
    an enemy. Leave it out when the piece is a friend.

    You can add castling, en passant, and promotion here or in legal_moves.
    The website only shows moves that legal_moves returns, so they have to
    come out of there eventually. A promotion is four Move values, one per
    piece, with promotion set to PieceType.QUEEN, ROOK, BISHOP, or KNIGHT.

    Example of the shape, not the rules:

        return [Move(square, destination)]
    """
    # unfinished("pseudo_legal_moves", "return the moves this piece can make, ignoring check.")
    piece = board.piece_at(square)
    if piece is None:
        return []
    match piece.type:
        case PieceType.PAWN:
            return get_pawn_pseudo_legal_moves(board, square, piece)
        case PieceType.KNIGHT:
            return get_single_offset_psuedo_legal_moves(board, square, piece, geo.KNIGHT_DELTAS) #fmt: skip
        case PieceType.BISHOP:
            return get_ray_pseudo_legal_moves(board, square, piece, geo.BISHOP_DELTAS)
        case PieceType.ROOK:
            return get_ray_pseudo_legal_moves(board, square, piece, geo.ROOK_DELTAS)
        case PieceType.QUEEN:
            return get_ray_pseudo_legal_moves(board, square, piece, geo.QUEEN_DELTAS)
        case PieceType.KING:
            return get_king_psuedo_legal_moves(board, square, piece)


def get_pawn_pseudo_legal_moves(board: Board, square: int, piece: Piece) -> list[Move]:
    """Pseudo-legal moves for the pawn on `square`.

    White advances by increasing the rank. Black advances by decreasing it.
    Includes the one-square push, the two-square push from the pawn's starting
    rank, diagonal captures, en passant onto `board.en_passant`, and promotion.
    A promotion is four moves, one per piece from `get_promote_moves`.
    Does not change `board`.
    """
    moves: list[Move] = []
    # in front
    if piece.color is Color.WHITE:
        in_front = geo.offset(square, 0, 1)
        two_in_front = geo.offset(square, 0, 2)
        promote = geo.rank_of(square) == 6
        can_move_two = geo.rank_of(square) == 1
    else:
        in_front = geo.offset(square, 0, -1)
        two_in_front = geo.offset(square, 0, -2)
        promote = geo.rank_of(square) == 1
        can_move_two = geo.rank_of(square) == 6

    if in_front is not None and board.piece_at(in_front) is None:
        if promote:
            moves.extend(get_promote_moves(square, in_front))
        else:
            moves.append(Move(square, in_front))

        # two moves
        if (
            two_in_front is not None
            and can_move_two
            and board.piece_at(two_in_front) is None
        ):
            moves.append(Move(square, two_in_front))
    # captures
    left_pawn_capture_moves = get_pawn_capture_square_one_direction(
        piece, square, board, -1, promote
    )
    right_pawn_capture_moves = get_pawn_capture_square_one_direction(
        piece, square, board, 1, promote
    )
    moves.extend(left_pawn_capture_moves)
    moves.extend(right_pawn_capture_moves)
    return moves


def get_pawn_capture_square_one_direction(
    piece: Piece, square: int, board: Board, direction: Literal[-1, 1], promote: bool
) -> list[Move]:
    """Captures one file beside `square`, or an empty list if that capture is unavailable.

    `direction` is -1 toward the a-file and +1 toward the h-file. The pawn
    captures one rank forward on that file. Landing on `board.en_passant` is
    an en passant capture. Landing on an enemy piece is a normal capture.
    When `promote` is true, a capture becomes four promotion moves.
    """
    moves: list[Move] = []
    if piece.color is Color.WHITE:
        direction_in_front = geo.offset(square, direction, 1)
    else:
        direction_in_front = geo.offset(square, direction, -1)

    if direction_in_front is not None:
        if direction_in_front == board.en_passant:
            moves.append(Move(square, direction_in_front))
        else:
            direction_in_front_piece = board.piece_at(direction_in_front)
            if (
                direction_in_front_piece is not None
                and direction_in_front_piece.color is piece.color.opposite
            ):
                if promote:
                    moves.extend(get_promote_moves(square, direction_in_front))
                else:
                    moves.append(Move(square, direction_in_front))
    return moves


def get_promote_moves(square: int, square_to: int) -> list[Move]:
    """One move from `square` to `square_to` for queen, rook, bishop, and knight.

    Each move sets `Move.promotion`. The pawn's color is unchanged. `apply_move`
    is what replaces the pawn with that piece.
    """
    return [
        Move(square, square_to, piece)
        for piece in [
            PieceType.QUEEN,
            PieceType.ROOK,
            PieceType.BISHOP,
            PieceType.KNIGHT,
        ]
    ]


def get_single_offset_psuedo_legal_moves(
    board: Board, square: int, piece: Piece, deltas: tuple[tuple[int, int], ...]
) -> list[Move]:
    """A move for each `(file_delta, rank_delta)` that lands on the board.

    Skips squares off the board and squares occupied by a friendly piece.
    An empty square or an enemy piece is included. Does not slide further
    than one step, so this fits knights and non-castling king moves.
    """
    moves: list[Move] = []
    potential_positions = [geo.offset(square, fd, rd) for fd, rd in deltas]
    for potential_position in potential_positions:
        if potential_position is not None:
            potential_square = board.piece_at(potential_position)
            if (
                potential_square is None
                or potential_square.color is piece.color.opposite
            ):
                moves.append(Move(square, potential_position))
    return moves


def get_ray_pseudo_legal_moves(
    board: Board, square: int, piece: Piece, deltas: tuple[tuple[int, int], ...]
) -> list[Move]:
    """Sliding moves along each direction in `deltas`.

    Each delta is one `(file_delta, rank_delta)` step, repeated to the edge.
    Empty squares are quiet moves. An enemy piece is a capture and ends that
    direction. A friendly piece ends that direction with no move onto it.
    """
    moves: list[Move] = []
    potential_rays: list[list[int]] = [geo.ray(square, fd, rd) for fd, rd in deltas]
    for ray in potential_rays:
        for potential_position in ray:
            if potential_position is not None:
                potential_square = board.piece_at(potential_position)
                if potential_square is None:
                    moves.append(Move(square, potential_position))
                elif potential_square.color is piece.color.opposite:
                    moves.append(Move(square, potential_position))
                    break  # captures piece
                else:
                    break  # hits same color piece
    return moves


def get_king_psuedo_legal_moves(board: Board, square: int, piece: Piece) -> list[Move]:
    """One-square king moves, plus castling when this side still has that right.

    Castling added here only requires the two squares beside the king to be
    empty. Whether the king is in check, or passes through check, belongs in
    `legal_moves`.
    """
    moves = get_single_offset_psuedo_legal_moves(board, square, piece, geo.KING_DELTAS)
    # castling
    if piece.color is Color.WHITE:
        if square == geo.parse_square("e1"):
            if "K" in board.castling and board.piece_at(
                geo.parse_square("h1")
            ) == Piece(Color.WHITE, PieceType.ROOK):
                moves = pseudo_castling_helper(board, square, 1, moves)
            if "Q" in board.castling and board.piece_at(
                geo.parse_square("a1")
            ) == Piece(Color.WHITE, PieceType.ROOK):
                moves = pseudo_castling_helper(board, square, -1, moves)
    else:
        if square == geo.parse_square("e8") and board.piece_at(
            geo.parse_square("h8")
        ) == Piece(Color.BLACK, PieceType.ROOK):
            if "k" in board.castling:
                moves = pseudo_castling_helper(board, square, 1, moves)
            if "q" in board.castling and board.piece_at(
                geo.parse_square("a8")
            ) == Piece(Color.BLACK, PieceType.ROOK):
                moves = pseudo_castling_helper(board, square, -1, moves)
    return moves


def pseudo_castling_helper(
    board: Board, square: int, direction: Literal[-1, 1], moves: list[Move]
) -> list[Move]:
    """Append a castle in `direction` when both squares the king crosses are empty.

    `direction` is +1 toward the h-file and -1 toward the a-file. The king
    moves two squares. Returns `moves` with that castle appended, or unchanged
    when either square is off the board or occupied.
    """
    one_over = geo.offset(square, direction, 0)
    target = geo.offset(square, direction * 2, 0)
    if (
        target
        and board.piece_at(target) is None
        and one_over
        and board.piece_at(one_over) is None
    ):
        moves.append(Move(square, target))
    return moves


def apply_move(board: Board, move: Move) -> None:
    """Play `move` by changing `board`. The return value is ignored.

    The website only calls this with a move that legal_moves just returned.
    The tests call it with a Move they built themselves. Either way, perform
    the move. Do not ask legal_moves whether it is allowed.

    Ordinary move: piece leaves from_square and occupies to_square.
    A piece that was already on to_square is captured.
    board.move_piece does that part and nothing else.

    Also update the bookkeeping, or later tests and FEN loads will drift:

    - If move.promotion is set, the piece on the destination becomes that
        piece, same color as the pawn that moved.
    - A king that moves two files is castling. Move the rook too.
        e1g1 rook h1 to f1. e1c1 rook a1 to d1.
        e8g8 rook h8 to f8. e8c8 rook a8 to d8.
    - A pawn that lands on board.en_passant captures the pawn that just
        double-stepped. That pawn is on the destination's file and the
        mover's old rank. Then clear the en passant square.
    - After a pawn double-step, set board.en_passant to the square the pawn
        skipped. After every other move, set it to None.
    - Castling rights are the set {'K', 'Q', 'k', 'q'}. Drop a side's rights
        when that king moves, when that rook moves, or when that rook is
        captured on its home square. K is h1, Q is a1, k is h8, q is a8.
    - halfmove_clock goes back to 0 on a pawn move or a capture, and
        otherwise increases by 1.
    - fullmove_number increases by 1 after Black moves.
    - board.turn flips at the end.
    """
    piece = board.piece_at(move.from_square)
    if piece:  # to remove type errors
        captured = board.move_piece(move.from_square, move.to_square)
        if captured is not None and captured.type is PieceType.ROOK:
            rook_move_or_capture(captured, board, move.to_square)
        if move.promotion is not None:
            board.place(move.to_square, Piece(piece.color, move.promotion))

        if piece.type is PieceType.KING:
            remove_castling_rights(piece, board, "kq")
            if abs(geo.file_of(move.to_square) - geo.file_of(move.from_square)) == 2:
                castle(board, move)
        elif piece.type is PieceType.ROOK:
            rook_move_or_capture(piece, board, move.from_square)

        if (
            piece.type == PieceType.PAWN
            and board.en_passant is not None
            and move.to_square == board.en_passant
        ):
            to_capture_file = geo.file_of(board.en_passant)
            to_capture_rank = geo.rank_of(board.en_passant)
            if piece.color is Color.WHITE:
                to_capture_rank -= 1
            else:
                to_capture_rank += 1
            board.squares[geo.make_square(to_capture_file, to_capture_rank)] = None

        if (
            piece.type is PieceType.PAWN
            and abs(geo.rank_of(move.to_square) - geo.rank_of(move.from_square)) == 2
        ):
            middle_rank = geo.rank_of((move.from_square + move.to_square) // 2)
            board.en_passant = geo.make_square(
                geo.file_of(move.from_square), middle_rank
            )
        else:
            board.en_passant = None

        if piece.type is PieceType.PAWN or captured is not None:
            board.halfmove_clock = 0
        else:
            board.halfmove_clock += 1

    if board.turn is Color.BLACK:
        board.fullmove_number += 1
    board.turn = board.turn.opposite


def rook_move_or_capture(piece: Piece, board: Board, square: int) -> None:
    """Drop the castling right tied to a rook on `square`.

    Called both when that rook moves away and when it is captured there.
    Only the four home corners matter: a1 drops White's queenside right, h1
    drops White's kingside right, and a8 and h8 do the same for Black.
    `piece` supplies the color. Any other square leaves the rights unchanged.
    """
    if piece.color is Color.WHITE:
        if square == geo.parse_square("a1"):
            remove_castling_rights(piece, board, "q")
        elif square == geo.parse_square("h1"):
            remove_castling_rights(piece, board, "k")
    else:
        if square == geo.parse_square("a8"):
            remove_castling_rights(piece, board, "q")
        elif square == geo.parse_square("h8"):
            remove_castling_rights(piece, board, "k")


def remove_castling_rights(
    piece: Piece, board: Board, side: Literal["k", "q", "kq"]
) -> None:
    """Remove `side`'s castling rights for `piece`'s color.

    `side` uses lowercase letters: "k" is kingside, "q" is queenside, and
    "kq" is both. White's rights are stored as the uppercase letters "K" and "Q".
    """
    if piece.color is Color.WHITE:
        board.castling -= set(side.upper())
    else:
        board.castling -= set(side)


def castle(board: Board, move: Move) -> None:
    """Move the rook after the king has already stepped two files.

    Queenside, the king lands on the c-file and the rook travels from the
    a-file to the d-file. Kingside, the king lands on the g-file and the rook
    travels from the h-file to the f-file. Both pieces stay on the king's rank.
    This does not move the king.
    """
    king_file_to, rank = geo.file_of(move.to_square), geo.rank_of(move.to_square)
    if king_file_to == 2:
        rook_file_from = 0
        rook_file_to = 3
    elif king_file_to == 6:
        rook_file_from = 7
        rook_file_to = 5
    board.move_piece(
        geo.make_square(rook_file_from, rank), geo.make_square(rook_file_to, rank)
    )


def is_attacked(board: Board, square: int, by_color: Color) -> bool:
    """True if any piece of color `by_color` attacks `square`.

    Attacking is not the same thing as having a legal move. A pinned piece
    still attacks. A king attacks the squares next to it even when stepping
    there would be illegal. Pawns attack diagonally forward, not straight
    ahead. A piece defends its own piece when it would be able to capture
    an enemy standing on that square.
    """
    for curr_square, piece in enumerate(board.squares):
        if piece is not None and piece.color is by_color:
            all_squares_opp_color = (
                []
            )  # accounts for pieces defending their own squares
            for opp_piece in board.squares:
                if (
                    opp_piece is None or opp_piece is piece
                ):  # empty or the attacking piece
                    all_squares_opp_color.append(opp_piece)
                else:
                    all_squares_opp_color.append(
                        Piece(by_color.opposite, opp_piece.type)
                    )  # make all others the opposite color
            board_all_other_pieces_opp_color = board.copy()
            board_all_other_pieces_opp_color.squares = all_squares_opp_color
            if piece.type is PieceType.PAWN:
                if piece.color is Color.WHITE:
                    rank_delta = 1
                else:
                    rank_delta = -1
                if (
                    geo.offset(curr_square, -1, rank_delta) == square
                    or geo.offset(curr_square, 1, rank_delta) == square
                ):
                    return True

            else:
                for move in pseudo_legal_moves(
                    board_all_other_pieces_opp_color, curr_square
                ):
                    if move.to_square == square:
                        return True
    return False


def is_in_check(board: Board, color: Color) -> bool:
    """True if `color`'s king is attacked by the other color.

    This does not depend on whose turn it is. board.find_king(color) is the
    king's square.
    """
    return is_attacked(board, board.find_king(color), color.opposite)


def legal_moves(board: Board, square: int | None = None) -> list[Move]:
    """Legal moves for the side whose turn it is.

    If `square` is given, only moves that start there. An empty square, or a
    square with the opponent's piece, produces [].

    A move is legal when the piece can make it and the mover's own king is
    not in check afterwards. Castling is illegal when the king is in check,
    crosses a checked square, or lands in check.

    Pass `square` as None to collect every legal move for the side to move.
    Castling also requires that the king is not currently in check and that
    the square it crosses is not attacked. `test_check` plays a candidate on
    a copy of the board and reports whether the mover ends up in check.
    """
    if square is None:  # find all legal moves
        legal_moves_list = []
        for sq in range(len(board.squares)):
            legal_moves_list.extend(legal_moves(board, sq))
        return legal_moves_list

    piece = board.piece_at(square)
    if piece is None or piece.color is not board.turn:
        return []

    moves = pseudo_legal_moves(board, square)
    legal_moves_list = []
    for move in moves:
        move_from_file = geo.file_of(move.from_square)
        move_to_file = geo.file_of(move.to_square)
        if (
            piece.type is PieceType.KING and abs(move_from_file - move_to_file) == 2
        ):  # castling
            middle_file = (move_from_file + move_to_file) // 2
            middle_square = geo.make_square(middle_file, geo.rank_of(move.from_square))
            if (
                not is_in_check(board, piece.color)
                and not test_check(board, piece, Move(move.from_square, middle_square))
                and not test_check(board, piece, move)
            ):
                legal_moves_list.append(move)
        elif not test_check(board, piece, move):
            legal_moves_list.append(move)

    return legal_moves_list


def test_check(board: Board, piece: Piece, move: Move) -> bool:
    """True if `piece`'s king is in check after `move` is played.

    The try is done on a copy, so `board` is left unchanged.
    """
    test_board = board.copy()
    apply_move(test_board, move)
    return is_in_check(test_board, piece.color)


def is_checkmate(board: Board, color: Color) -> bool:
    """True when `color` is in check and has no legal move.

    The website calls this with board.turn. Stalemate is not checkmate.
    """
    return is_in_check(board, color) and len(legal_moves(board)) == 0


def is_stalemate(board: Board, color: Color) -> bool:
    """True when `color` is not in check and has no legal move."""
    return not is_in_check(board, color) and len(legal_moves(board)) == 0
