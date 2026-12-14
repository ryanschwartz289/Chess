"""Ask each stub whether it has been replaced. Correctness stays in the tests."""

from __future__ import annotations

from engine.board import Board
from engine.geometry import parse_square
from engine.rules import (
    apply_move,
    is_attacked,
    is_checkmate,
    is_in_check,
    is_stalemate,
    legal_moves,
    pseudo_legal_moves,
)
from engine.search import choose_move
from engine.todo import EngineTodo
from engine.types import Color, Move, PieceType
from engine.game import format_user_error


def checklist() -> dict:
    specs = [
        ("pseudo_legal_moves", "How the pieces move", "engine/rules.py", _pseudo),
        ("apply_move", "Playing a move", "engine/rules.py", _apply),
        ("is_attacked", "Attacks", "engine/rules.py", _attacked),
        ("is_in_check", "Check", "engine/rules.py", _check),
        ("legal_moves", "Legal moves", "engine/rules.py", _legal),
        ("is_checkmate", "Checkmate", "engine/rules.py", _mate),
        ("is_stalemate", "Stalemate", "engine/rules.py", _stale),
        ("choose_move", "Your engine", "engine/search.py", _engine),
    ]
    items = []
    for name, title, where, probe in specs:
        try:
            result = probe()
        except EngineTodo:
            result = {"state": "todo", "detail": "Still the original stub."}
        except Exception as exc:  # noqa: BLE001
            result = {"state": "error", "detail": format_user_error(exc)}
        items.append({"id": name, "title": title, "where": where, **result})
    return {"items": items}


def _pseudo() -> dict:
    moves = pseudo_legal_moves(Board.start(), parse_square("e2"))
    if not isinstance(moves, list):
        return {"state": "error", "detail": "Expected a list of Move."}
    return {"state": "ready", "detail": f"Returned {len(moves)} moves for the pawn on e2."}


def _apply() -> dict:
    board = Board.start()
    apply_move(board, Move(parse_square("e2"), parse_square("e4")))
    pawn = board.piece_at(parse_square("e4"))
    if (
        pawn is not None
        and pawn.type is PieceType.PAWN
        and pawn.color is Color.WHITE
        and board.piece_at(parse_square("e2")) is None
        and board.turn is Color.BLACK
    ):
        return {"state": "ready", "detail": "Played e2-e4 and gave Black the turn."}
    return {
        "state": "error",
        "detail": "Ran, but the white pawn did not end on e4 with Black to move.",
    }


def _attacked() -> dict:
    hit = is_attacked(Board.start(), parse_square("e2"), Color.WHITE)
    if not isinstance(hit, bool):
        return {"state": "error", "detail": "Expected True or False."}
    return {"state": "ready", "detail": "Runs on the starting position."}


def _check() -> dict:
    hit = is_in_check(Board.start(), Color.WHITE)
    if not isinstance(hit, bool):
        return {"state": "error", "detail": "Expected True or False."}
    if hit:
        return {"state": "ready", "detail": "Runs, but it says White is in check at the start."}
    return {"state": "ready", "detail": "Starting position is not check."}


def _legal() -> dict:
    moves = legal_moves(Board.start())
    if not isinstance(moves, list):
        return {"state": "error", "detail": "Expected a list of Move."}
    return {"state": "ready", "detail": f"Returned {len(moves)} moves from the starting position."}


def _mate() -> dict:
    hit = is_checkmate(Board.start(), Color.WHITE)
    if not isinstance(hit, bool):
        return {"state": "error", "detail": "Expected True or False."}
    if hit:
        return {"state": "ready", "detail": "Runs, but it says the starting position is checkmate."}
    return {"state": "ready", "detail": "Starting position is not checkmate."}


def _stale() -> dict:
    hit = is_stalemate(Board.start(), Color.WHITE)
    if not isinstance(hit, bool):
        return {"state": "error", "detail": "Expected True or False."}
    if hit:
        return {"state": "ready", "detail": "Runs, but it says the starting position is stalemate."}
    return {"state": "ready", "detail": "Starting position is not stalemate."}


def _engine() -> dict:
    move = choose_move(Board.start())
    if not isinstance(move, Move):
        return {"state": "error", "detail": "Expected a Move."}
    return {"state": "ready", "detail": f"Chose {move.uci()} from the starting position."}
