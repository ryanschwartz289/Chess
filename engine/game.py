"""One local game. Talks to your rules and remembers the position."""

from __future__ import annotations

import json
import traceback
from pathlib import Path

from engine.board import Board
from engine.geometry import file_of, parse_square, rank_of, square_name
from engine.openings import opening_name
from engine.rules import (
    apply_move,
    is_checkmate,
    is_in_check,
    is_stalemate,
    legal_moves,
    pseudo_legal_moves,
)
from engine.search import choose_move
from engine.todo import EngineTodo
from engine.types import Move, PieceType

STATE_PATH = Path(__file__).resolve().parent.parent / ".local" / "game.json"
PROJECT_ROOT = STATE_PATH.parent.parent


def format_user_error(exc: BaseException) -> str:
    frames = traceback.extract_tb(exc.__traceback__)
    own = [frame for frame in frames if _is_project_frame(frame.filename)]
    where = own[-1] if own else (frames[-1] if frames else None)
    if where is None:
        return f"{exc.__class__.__name__}: {exc}"
    return f"{exc.__class__.__name__}: {exc} ({Path(where.filename).name}:{where.lineno})"


def _is_project_frame(filename: str) -> bool:
    try:
        Path(filename).resolve().relative_to(PROJECT_ROOT)
    except ValueError:
        return False
    return True


class Game:
    def __init__(self) -> None:
        self.board = Board.start()
        self.history: list[str] = []
        self.undo_stack: list[str] = [self.board.to_fen()]
        self.last_move: Move | None = None

    @classmethod
    def load(cls) -> Game:
        game = cls()
        if not STATE_PATH.exists():
            return game
        try:
            data = json.loads(STATE_PATH.read_text())
            stack = data["stack"]
            game.board = Board.from_fen(stack[-1])
            game.undo_stack = stack
            game.history = list(data.get("history", []))
            last = data.get("last")
            game.last_move = Move.from_uci(last) if last else None
        except (OSError, KeyError, ValueError, json.JSONDecodeError):
            return cls()
        return game

    def save(self) -> None:
        STATE_PATH.parent.mkdir(exist_ok=True)
        payload = {
            "stack": self.undo_stack,
            "history": self.history,
            "last": None if self.last_move is None else self.last_move.uci(),
        }
        temporary = STATE_PATH.with_suffix(".json.tmp")
        temporary.write_text(json.dumps(payload))
        temporary.replace(STATE_PATH)

    def reset(self) -> dict:
        self.board = Board.start()
        self.history = []
        self.undo_stack = [self.board.to_fen()]
        self.last_move = None
        self.save()
        return self.snapshot()

    def undo(self) -> dict:
        if len(self.undo_stack) <= 1:
            return self.snapshot(notice={"level": "info", "text": "Nothing to undo."})
        self.undo_stack.pop()
        if self.history:
            self.history.pop()
        self.board = Board.from_fen(self.undo_stack[-1])
        self.last_move = Move.from_uci(self.history[-1]) if self.history else None
        self.save()
        return self.snapshot()

    def load_fen(self, fen: str) -> dict:
        try:
            board = Board.from_fen(fen.strip())
        except ValueError as exc:
            return self.snapshot(notice={"level": "error", "text": str(exc)})
        self.board = board
        self.history = []
        self.undo_stack = [board.to_fen()]
        self.last_move = None
        self.save()
        return self.snapshot()

    def select(self, square_text: str) -> dict:
        try:
            square = parse_square(square_text)
        except ValueError as exc:
            return {"moves": [], "selectable": False, "notice": {"level": "error", "text": str(exc)}}

        piece = self.board.piece_at(square)
        if piece is None:
            return {
                "moves": [],
                "selectable": False,
                "notice": {"level": "info", "text": "No piece on that square."},
            }
        if piece.color is not self.board.turn:
            return {
                "moves": [],
                "selectable": False,
                "notice": {"level": "info", "text": f"{self.board.turn.name_title} to move."},
            }
        if self._result()[0] is not None:
            return {
                "moves": [],
                "selectable": False,
                "notice": {"level": "info", "text": "The game is over."},
            }

        try:
            moves = legal_moves(self.board, square)
        except EngineTodo as exc:
            return {
                "moves": [],
                "selectable": True,
                "notice": {"level": "todo", "text": str(exc)},
            }
        except Exception as exc:  # noqa: BLE001 — surface their bug in the UI
            return {
                "moves": [],
                "selectable": True,
                "notice": {"level": "error", "text": format_user_error(exc)},
            }

        return {
            "moves": [_move_payload(move) for move in moves if move.from_square == square],
            "selectable": True,
            "notice": None,
        }

    def play(self, from_text: str, to_text: str, promotion: str | None) -> dict:
        if self._result()[0] is not None:
            return self.snapshot(notice={"level": "info", "text": "The game is over."})
        try:
            origin = parse_square(from_text)
            target = parse_square(to_text)
            requested = PieceType(promotion) if promotion else None
        except ValueError as exc:
            return self.snapshot(notice={"level": "error", "text": str(exc)})

        try:
            candidates = [
                move
                for move in legal_moves(self.board, origin)
                if move.to_square == target and move.from_square == origin
            ]
        except EngineTodo as exc:
            return self.snapshot(notice={"level": "todo", "text": str(exc)})
        except Exception as exc:  # noqa: BLE001
            return self.snapshot(notice={"level": "error", "text": format_user_error(exc)})

        if not candidates:
            return self.snapshot(
                notice={
                    "level": "error",
                    "text": f"{from_text}{to_text} is not a legal move.",
                }
            )

        promotions = [move for move in candidates if move.promotion is not None]
        if promotions and requested is None:
            return self.snapshot(
                promotion_required=True,
                promotion_from=from_text,
                promotion_to=to_text,
            )
        if requested is not None:
            chosen = [move for move in candidates if move.promotion is requested]
            if not chosen:
                letters = ", ".join(sorted({move.promotion.value for move in promotions if move.promotion}))
                hint = f" Promotions legal_moves returned: {letters}." if letters else ""
                return self.snapshot(
                    notice={
                        "level": "error",
                        "text": f"No legal {from_text}{to_text}{requested.value} move.{hint}",
                    }
                )
            move = chosen[0]
        else:
            plain = [item for item in candidates if item.promotion is None]
            move = plain[0] if plain else candidates[0]

        trial = self.board.copy()
        try:
            apply_move(trial, move)
        except EngineTodo as exc:
            return self.snapshot(notice={"level": "todo", "text": str(exc)})
        except Exception as exc:  # noqa: BLE001
            return self.snapshot(notice={"level": "error", "text": format_user_error(exc)})

        self.board = trial
        self.history.append(move.uci())
        self.undo_stack.append(self.board.to_fen())
        self.last_move = move
        self.save()
        return self.snapshot()

    def engine_move(self) -> dict:
        if self._result()[0] is not None:
            return self.snapshot(notice={"level": "info", "text": "The game is over."})
        try:
            move = choose_move(self.board.copy())
        except EngineTodo as exc:
            return self.snapshot(notice={"level": "todo", "text": str(exc)})
        except Exception as exc:  # noqa: BLE001
            return self.snapshot(notice={"level": "error", "text": format_user_error(exc)})
        if not isinstance(move, Move):
            return self.snapshot(notice={"level": "error", "text": "choose_move did not return a Move."})
        promotion = None if move.promotion is None else move.promotion.value
        return self.play(square_name(move.from_square), square_name(move.to_square), promotion)

    def snapshot(
        self,
        notice: dict | None = None,
        promotion_required: bool = False,
        promotion_from: str | None = None,
        promotion_to: str | None = None,
    ) -> dict:
        result, detail, rules_error, in_check = self._status()
        pieces = []
        for square, piece in enumerate(self.board.squares):
            if piece is None:
                continue
            pieces.append(
                {
                    "square": square_name(square),
                    "color": piece.color.value,
                    "type": piece.type.value,
                }
            )
        last = None
        if self.last_move is not None:
            last = {
                "from": square_name(self.last_move.from_square),
                "to": square_name(self.last_move.to_square),
            }
        return {
            "fen": self.board.to_fen(),
            "opening": opening_name(self.undo_stack),
            "turn": self.board.turn.value,
            "in_check": in_check,
            "result": result,
            "result_detail": detail,
            "rules_error": rules_error,
            "last_move": last,
            "history": self._history_view(),
            "pieces": pieces,
            "notice": notice,
            "promotion_required": promotion_required,
            "promotion_from": promotion_from,
            "promotion_to": promotion_to,
        }

    def _result(self) -> tuple[str | None, str | None]:
        result, detail, _error, _check = self._status()
        return result, detail

    def _status(self) -> tuple[str | None, str | None, str | None, bool | None]:
        turn = self.board.turn
        in_check, check_error = _try_rule(is_in_check, self.board, turn)
        mate, mate_error = _try_rule(is_checkmate, self.board, turn)
        stale, stale_error = _try_rule(is_stalemate, self.board, turn)
        rules_error = next((error for error in (check_error, mate_error, stale_error) if error), None)

        result = None
        detail = None
        if mate is True:
            result = "0-1" if turn.value == "w" else "1-0"
            detail = "checkmate"
        elif stale is True:
            result = "1/2-1/2"
            detail = "stalemate"
        return result, detail, rules_error, in_check if isinstance(in_check, bool) else None

    def _history_view(self) -> list[dict]:
        shown = []
        for index, uci in enumerate(self.history):
            if index >= len(self.undo_stack):
                break
            try:
                before = Board.from_fen(self.undo_stack[index])
                shown.append(describe_move(before, Move.from_uci(uci)))
            except (ValueError, EngineTodo, IndexError):
                shown.append(_plain_move(uci))
        return shown


def describe_move(board: Board, move: Move) -> dict:
    """Figurine notation for one move: destination, piece, and capture.

    Pawns are just the square they landed on (`e4`). Other pieces keep their
    type so the page can draw an icon. Castling is `O-O` or `O-O-O`.
    """
    piece = board.piece_at(move.from_square)
    if piece is None:
        raise ValueError("no piece on the origin square")
    trial = board.copy()
    apply_move(trial, move)
    suffix = _check_suffix(trial)
    to_name = square_name(move.to_square)
    from_name = square_name(move.from_square)
    if piece.type is PieceType.KING and abs(file_of(move.from_square) - file_of(move.to_square)) == 2:
        castle = "K" if file_of(move.to_square) > file_of(move.from_square) else "Q"
        return {
            "piece": piece.type.value,
            "to": to_name,
            "capture": False,
            "file": "",
            "rank": "",
            "promotion": None,
            "suffix": suffix,
            "castle": castle,
        }
    capture = board.piece_at(move.to_square) is not None or (
        piece.type is PieceType.PAWN and board.en_passant == move.to_square
    )
    if piece.type is PieceType.PAWN:
        file_letter = from_name[0] if capture else ""
        rank_letter = ""
    else:
        file_letter, rank_letter = _ambiguity(board, piece, move)
    return {
        "piece": piece.type.value,
        "to": to_name,
        "capture": capture,
        "file": file_letter,
        "rank": rank_letter,
        "promotion": None if move.promotion is None else move.promotion.value,
        "suffix": suffix,
        "castle": None,
    }


def _ambiguity(board: Board, piece, move: Move) -> tuple[str, str]:
    """File and rank letters needed when another piece could land on the same square."""
    try:
        pool = legal_moves(board)
    except (EngineTodo, Exception):  # noqa: BLE001 — their generator can still crash on castling
        pool = []
        for square in range(64):
            occupant = board.piece_at(square)
            if occupant is None or occupant.color is not piece.color or occupant.type is not piece.type:
                continue
            try:
                pool.extend(pseudo_legal_moves(board, square))
            except (EngineTodo, Exception):  # noqa: BLE001
                continue
    others = []
    for candidate in pool:
        if candidate.from_square == move.from_square or candidate.to_square != move.to_square:
            continue
        if candidate.promotion != move.promotion:
            continue
        mover = board.piece_at(candidate.from_square)
        if mover is None or mover.type is not piece.type or mover.color is not piece.color:
            continue
        others.append(candidate)
    if not others:
        return "", ""
    origin = square_name(move.from_square)
    same_file = any(file_of(item.from_square) == file_of(move.from_square) for item in others)
    same_rank = any(rank_of(item.from_square) == rank_of(move.from_square) for item in others)
    if not same_file:
        return origin[0], ""
    if not same_rank:
        return "", origin[1]
    return origin[0], origin[1]


def _check_suffix(board: Board) -> str:
    try:
        if is_checkmate(board, board.turn):
            return "#"
    except (EngineTodo, Exception):  # noqa: BLE001
        pass
    try:
        if is_in_check(board, board.turn):
            return "+"
    except (EngineTodo, Exception):  # noqa: BLE001
        pass
    return ""


def _plain_move(uci: str) -> dict:
    to = uci[2:4] if len(uci) >= 4 else uci
    return {
        "piece": "p",
        "to": to,
        "capture": False,
        "file": "",
        "rank": "",
        "promotion": uci[4] if len(uci) == 5 else None,
        "suffix": "",
        "castle": None,
    }


def _try_rule(fn, *args):
    try:
        return fn(*args), None
    except EngineTodo:
        return None, None
    except Exception as exc:  # noqa: BLE001
        return None, format_user_error(exc)


def _move_payload(move: Move) -> dict:
    return {
        "from": square_name(move.from_square),
        "to": square_name(move.to_square),
        "promotion": None if move.promotion is None else move.promotion.value,
        "uci": move.uci(),
    }
