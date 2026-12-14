# Chess

The board, pieces, and game shell are done. Piece movement, check, castling, and mate are not. Those functions are in `engine/rules.py`, and the tests next to them say what they should do.

React draws the board and asks Python which moves are legal. When you write an engine, it goes in `engine/search.py` and the **Engine move** button will play it.

## Run it

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cd web && npm install && cd ..
scripts/dev.sh
```

Open http://127.0.0.1:5173. The site needs the Python server on port 8000, which that script starts.

## Where to write code

`engine/rules.py` is the file. A reasonable order:

1. `pseudo_legal_moves` — how each piece travels, ignoring check
2. `apply_move` — play that move, including captures and the FEN fields
3. `is_attacked` and `is_in_check`
4. `legal_moves` — drop any move that leaves your own king in check
5. Castling, en passant, and promotion
6. `is_checkmate` and `is_stalemate`

`engine/search.py` is for later. Square numbers, FEN, and copying a position are already in `engine/geometry.py` and `engine/board.py`.

```bash
pytest tests/test_board.py -q      # already passing
pytest tests/test_pieces.py -q     # your move generation
pytest tests/test_apply.py -q
pytest tests/test_check.py -q
pytest tests/test_special.py -q
pytest tests/test_game_end.py -q
```

The other test files fail until you replace the stubs. That is the assignment, not a broken project.
