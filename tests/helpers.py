import pytest

from engine.geometry import parse_square, square_name
from engine.rules import legal_moves, pseudo_legal_moves
from engine.todo import EngineTodo


def call(fn, *args, **kwargs):
    __tracebackhide__ = True
    try:
        return fn(*args, **kwargs)
    except EngineTodo as exc:
        reason = str(exc)
    pytest.fail(reason)


def pseudo_ucis(board, name: str) -> set[str]:
    origin = parse_square(name)
    moves = call(pseudo_legal_moves, board, origin)
    return {move.uci() for move in moves}


def pseudo_targets(board, name: str) -> set[str]:
    origin = parse_square(name)
    moves = call(pseudo_legal_moves, board, origin)
    assert all(move.from_square == origin for move in moves), "a move started on the wrong square"
    return {square_name(move.to_square) for move in moves}


def legal_ucis(board, name: str | None = None) -> set[str]:
    square = None if name is None else parse_square(name)
    moves = call(legal_moves, board, square)
    return {move.uci() for move in moves}
