"""Stockfish chooses the move for the Engine move button."""

from __future__ import annotations

import select
import shutil
import subprocess
import time
from pathlib import Path

from engine.board import Board
from engine.types import Move

# How long Stockfish may think. The first call also spends part of this
# loading its evaluation network, so keep it long enough for a real search.
MOVETIME_MS = 800
_TIMEOUT_SECONDS = 8


def choose_move(board: Board) -> Move:
    """Ask Stockfish for a move in this position.

    Does not change `board`. The website copies the position, then plays the
    returned move through the normal rules.
    """
    fen = board.to_fen()
    proc = subprocess.Popen(
        [_stockfish_path()],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    )
    deadline = time.monotonic() + _TIMEOUT_SECONDS
    pending = b""
    try:
        assert proc.stdin is not None and proc.stdout is not None
        _send(proc, "uci")
        pending = _read_until(proc, b"uciok", deadline, pending)
        _send(proc, "isready")
        pending = _read_until(proc, b"readyok", deadline, pending)
        _send(proc, f"position fen {fen}")
        _send(proc, f"go movetime {MOVETIME_MS}")
        best, pending = _read_until(proc, b"bestmove", deadline, pending, keep=True)
        _send(proc, "quit")
    finally:
        if proc.poll() is None:
            proc.kill()
        proc.wait(timeout=2)

    uci = best.split()[1]
    if uci == "(none)":
        raise ValueError("Stockfish has no legal move.")
    return Move.from_uci(uci)


def _stockfish_path() -> str:
    found = shutil.which("stockfish")
    if found:
        return found
    for candidate in ("/opt/homebrew/bin/stockfish", "/usr/local/bin/stockfish"):
        if Path(candidate).is_file():
            return candidate
    raise FileNotFoundError("Stockfish is not installed. Install it with `brew install stockfish`.")


def _send(proc: subprocess.Popen[bytes], command: str) -> None:
    assert proc.stdin is not None
    proc.stdin.write((command + "\n").encode())
    proc.stdin.flush()


def _read_until(
    proc: subprocess.Popen[bytes],
    prefix: bytes,
    deadline: float,
    pending: bytes,
    keep: bool = False,
) -> bytes | tuple[str, bytes]:
    """Read stdout until a line starts with prefix. Return the leftover bytes.

    When keep is true, also return that matching line as text.
    """
    assert proc.stdout is not None
    while True:
        while b"\n" in pending:
            line, pending = pending.split(b"\n", 1)
            if line.startswith(prefix):
                if keep:
                    return line.decode(), pending
                return pending
        remaining = deadline - time.monotonic()
        if remaining <= 0 or not select.select([proc.stdout], [], [], remaining)[0]:
            raise TimeoutError("Stockfish took too long.")
        chunk = proc.stdout.read1(4096)
        if not chunk:
            raise RuntimeError("Stockfish closed before it chose a move.")
        pending += chunk
