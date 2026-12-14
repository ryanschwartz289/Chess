import { useEffect, useRef, useState } from "react";
import { engineMove, fetchChecklist, fetchGame, loadFen, playMove, resetGame, selectSquare, undoMove } from "./api";
import { Board } from "./Board";
import { PieceArt } from "./pieces";
import type { ChecklistItem, GameState, LegalMove, Notice, Piece, PieceType } from "./types";

const PROMOTIONS: PieceType[] = ["q", "r", "b", "n"];
const PROMOTION_NAMES: Record<PieceType, string> = {
  q: "Queen",
  r: "Rook",
  b: "Bishop",
  n: "Knight",
  p: "Pawn",
  k: "King",
};

function pieceAt(pieces: Piece[], square: string) {
  return pieces.find((piece) => piece.square === square);
}

function pawnPromotion(pieces: Piece[], from: string, to: string) {
  const piece = pieceAt(pieces, from);
  if (!piece || piece.type !== "p") return false;
  return (piece.color === "w" && to.endsWith("8")) || (piece.color === "b" && to.endsWith("1"));
}

function statusText(game: GameState) {
  if (game.result_detail === "checkmate") {
    return game.result === "1-0" ? "Checkmate. White wins." : "Checkmate. Black wins.";
  }
  if (game.result_detail === "stalemate") return "Stalemate.";
  const who = game.turn === "w" ? "White" : "Black";
  if (game.in_check) return `${who} is in check.`;
  return `${who} to move.`;
}

function moveRows(history: string[]) {
  const rows: { n: number; white: string; black: string }[] = [];
  for (let index = 0; index < history.length; index += 2) {
    rows.push({
      n: index / 2 + 1,
      white: history[index],
      black: history[index + 1] ?? "",
    });
  }
  return rows;
}

export function App() {
  const [game, setGame] = useState<GameState | null>(null);
  const [checklist, setChecklist] = useState<ChecklistItem[]>([]);
  const [selected, setSelected] = useState<string | null>(null);
  const [targets, setTargets] = useState<LegalMove[]>([]);
  const [notice, setNotice] = useState<Notice | null>(null);
  const [flipped, setFlipped] = useState(false);
  const [offline, setOffline] = useState(false);
  const [fenDraft, setFenDraft] = useState("");
  const [promo, setPromo] = useState<{ from: string; to: string } | null>(null);
  const fenRef = useRef<HTMLInputElement>(null);

  function remember(next: GameState) {
    setGame(next);
    setNotice(next.notice);
    setOffline(false);
    if (document.activeElement !== fenRef.current) setFenDraft(next.fen);
    if (next.promotion_required && next.promotion_from && next.promotion_to) {
      setPromo({ from: next.promotion_from, to: next.promotion_to });
      return;
    }
    if (!next.notice) {
      setSelected(null);
      setTargets([]);
    }
  }

  async function refresh() {
    try {
      const [next, list] = await Promise.all([fetchGame(), fetchChecklist()]);
      setGame(next);
      setChecklist(list.items);
      setOffline(false);
      if (document.activeElement !== fenRef.current) setFenDraft(next.fen);
    } catch {
      setOffline(true);
    }
  }

  useEffect(() => {
    void refresh();
  }, []);

  async function choose(square: string) {
    if (!game || game.result) return;
    const result = await selectSquare(square);
    setNotice(result.notice);
    if (!result.selectable) {
      setSelected(null);
      setTargets([]);
      return;
    }
    setSelected(square);
    setTargets(result.moves);
  }

  async function move(from: string, to: string, promotion?: string) {
    if (!game || game.result) return;
    const mover = pieceAt(game.pieces, from);
    const occupant = pieceAt(game.pieces, to);
    if (mover && occupant && occupant.color === mover.color) {
      await choose(to);
      return;
    }
    if (!promotion && pawnPromotion(game.pieces, from, to)) {
      setPromo({ from, to });
      return;
    }
    try {
      remember(await playMove(from, to, promotion));
      const list = await fetchChecklist();
      setChecklist(list.items);
    } catch (error) {
      setNotice({
        level: "error",
        text: error instanceof Error ? error.message : "Could not play that move.",
      });
    }
  }

  function onSquare(square: string) {
    if (!game || game.result) return;
    if (selected === square) {
      setSelected(null);
      setTargets([]);
      setNotice(null);
      return;
    }
    if (selected) {
      void move(selected, square);
      return;
    }
    if (!pieceAt(game.pieces, square)) return;
    void choose(square);
  }

  const rows = game ? moveRows(game.history) : [];
  const promoColor = promo && game ? (pieceAt(game.pieces, promo.from)?.color ?? game.turn) : "w";

  return (
    <div className="page">
      <header className="mast">
        <div>
          <h1>Chess</h1>
          <p>The board is finished. The rules are in <code>engine/rules.py</code>.</p>
        </div>
      </header>

      <section className="stage">
        {offline && (
          <p className="banner error">The Python server is not running. Start it with <code>scripts/dev.sh</code>.</p>
        )}
        {game?.result_detail && <p className="banner result">{statusText(game)}</p>}
        <Board
          pieces={game?.pieces ?? []}
          selected={selected}
          targets={targets}
          lastMove={game?.last_move ?? null}
          inCheck={game?.in_check ?? false}
          turn={game?.turn ?? "w"}
          flipped={flipped}
          onSquare={onSquare}
          onMove={(from, to) => void move(from, to)}
        />
      </section>

      <aside className="side">
        <div className="turn">
          <span className={game?.turn === "b" ? "disc black" : "disc"} />
          <strong>{game ? statusText(game) : "Loading the board…"}</strong>
        </div>

        {notice && <p className={`banner ${notice.level}`}>{notice.text}</p>}
        {game?.rules_error && <p className="banner error">{game.rules_error}</p>}

        <div className="actions">
          <button
            type="button"
            onClick={() => {
              setSelected(null);
              setTargets([]);
              setPromo(null);
              void resetGame().then(remember);
            }}
          >
            New game
          </button>
          <button type="button" onClick={() => void undoMove().then(remember)}>
            Undo
          </button>
          <button type="button" onClick={() => setFlipped((value) => !value)}>
            Flip
          </button>
          <button type="button" onClick={() => void engineMove().then(remember)}>
            Engine move
          </button>
        </div>

        <form
          className="fen"
          onSubmit={(event) => {
            event.preventDefault();
            setSelected(null);
            setTargets([]);
            void loadFen(fenDraft).then(remember);
          }}
        >
          <label htmlFor="fen">FEN</label>
          <input
            id="fen"
            ref={fenRef}
            value={fenDraft}
            spellCheck={false}
            onChange={(event) => setFenDraft(event.target.value)}
          />
          <button type="submit">Load</button>
        </form>

        <div className="moves">
          <h2>Moves</h2>
          {rows.length === 0 ? (
            <p className="muted">Moves land here once a move is played. They show in UCI, like e2e4.</p>
          ) : (
            <ol>
              {rows.map((row) => (
                <li key={row.n}>
                  <span>{row.n}.</span>
                  <span>{row.white}</span>
                  <span>{row.black}</span>
                </li>
              ))}
            </ol>
          )}
        </div>

        <div className="checks">
          <h2>Your functions</h2>
          <ul>
            {checklist.map((item) => (
              <li key={item.id} className={item.state}>
                <span className="mark" aria-hidden="true" />
                <span>
                  <strong>{item.title}</strong>
                  <code>{item.where}</code>
                  <em>{item.detail}</em>
                </span>
              </li>
            ))}
          </ul>
        </div>
        <p className="credit">Pieces by Cburnett, CC BY-SA 3.0.</p>
      </aside>

      {promo && (
        <div className="modal-back">
          <div className="modal" role="dialog" aria-label="Choose a promotion piece">
            <h2>Promote the pawn</h2>
            <div className="promo-row">
              {PROMOTIONS.map((type) => (
                <button
                  key={type}
                  type="button"
                  aria-label={PROMOTION_NAMES[type]}
                  onClick={() => {
                    const choice = promo;
                    setPromo(null);
                    void move(choice.from, choice.to, type);
                  }}
                >
                  <PieceArt type={type} color={promoColor} />
                  <span>{PROMOTION_NAMES[type]}</span>
                </button>
              ))}
            </div>
            <button type="button" className="texty" onClick={() => setPromo(null)}>
              Cancel
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
