import { useRef, useState } from "react";
import type { LegalMove, Piece } from "./types";
import { PieceArt } from "./pieces";

type Props = {
  pieces: Piece[];
  selected: string | null;
  targets: LegalMove[];
  lastMove: { from: string; to: string } | null;
  inCheck: boolean;
  turn: "w" | "b";
  flipped: boolean;
  onSquare: (square: string) => void;
  onMove: (from: string, to: string) => void;
};

const FILES = ["a", "b", "c", "d", "e", "f", "g", "h"];

function pieceAt(pieces: Piece[], square: string) {
  return pieces.find((piece) => piece.square === square);
}

function squareName(file: number, rank: number) {
  return FILES[file] + String(rank + 1);
}

function squareUnderPointer(x: number, y: number) {
  for (const element of document.elementsFromPoint(x, y)) {
    if (!(element instanceof Element)) continue;
    const square = element.closest<HTMLElement>("[data-square]")?.dataset.square;
    if (square) return square;
  }
  return null;
}

export function Board({
  pieces,
  selected,
  targets,
  lastMove,
  inCheck,
  turn,
  flipped,
  onSquare,
  onMove,
}: Props) {
  const files = flipped ? [7, 6, 5, 4, 3, 2, 1, 0] : [0, 1, 2, 3, 4, 5, 6, 7];
  const ranks = flipped ? [0, 1, 2, 3, 4, 5, 6, 7] : [7, 6, 5, 4, 3, 2, 1, 0];
  const destinations = new Set(targets.map((move) => move.to));
  const [ghost, setGhost] = useState<{ from: string; x: number; y: number } | null>(null);
  const drag = useRef<{ from: string; pointerId: number; x: number; y: number; moved: boolean } | null>(null);

  function finish(event: React.PointerEvent<HTMLButtonElement>) {
    const current = drag.current;
    if (!current || event.pointerId !== current.pointerId) return;
    drag.current = null;
    setGhost(null);
    const to = squareUnderPointer(event.clientX, event.clientY);
    if (current.moved && to && to !== current.from) {
      onMove(current.from, to);
      return;
    }
    onSquare(to ?? current.from);
  }

  const ghostPiece = ghost ? pieceAt(pieces, ghost.from) : undefined;

  return (
    <div className="frame">
      <div className="rank-labels">
        {ranks.map((rank) => (
          <span key={rank}>{rank + 1}</span>
        ))}
      </div>
      <div className="squares">
        {ranks.flatMap((rank) =>
          files.map((file) => {
            const name = squareName(file, rank);
            const piece = pieceAt(pieces, name);
            const dark = (file + rank) % 2 === 0;
            const classes = [
              "square",
              dark ? "dark" : "light",
              selected === name ? "selected" : "",
              lastMove && (lastMove.from === name || lastMove.to === name) ? "last" : "",
              inCheck && piece?.type === "k" && piece.color === turn ? "check" : "",
            ]
              .filter(Boolean)
              .join(" ");
            const targeted = destinations.has(name);
            const capture =
              targeted &&
              (piece != null ||
                (selected != null &&
                  pieceAt(pieces, selected)?.type === "p" &&
                  selected[0] !== name[0]));
            return (
              <button
                key={name}
                type="button"
                className={classes}
                data-square={name}
                aria-label={piece ? `${name} ${piece.color === "w" ? "white" : "black"} ${piece.type}` : name}
                onPointerDown={(event) => {
                  if (event.button !== 0) return;
                  const from = selected && pieceAt(pieces, selected) && !piece ? selected : name;
                  const originPiece = pieceAt(pieces, from);
                  if (!originPiece) return;
                  event.currentTarget.setPointerCapture(event.pointerId);
                  drag.current = {
                    from,
                    pointerId: event.pointerId,
                    x: event.clientX,
                    y: event.clientY,
                    moved: false,
                  };
                }}
                onPointerMove={(event) => {
                  const current = drag.current;
                  if (!current || event.pointerId !== current.pointerId) return;
                  if (Math.hypot(event.clientX - current.x, event.clientY - current.y) < 6) return;
                  current.moved = true;
                  setGhost({ from: current.from, x: event.clientX, y: event.clientY });
                }}
                onPointerUp={finish}
                onPointerCancel={finish}
              >
                {piece && ghost?.from !== name && <PieceArt type={piece.type} color={piece.color} />}
                {targeted && <span className={capture ? "capture" : "dot"} />}
              </button>
            );
          }),
        )}
      </div>
      <div className="file-labels">
        {files.map((file) => (
          <span key={file}>{FILES[file]}</span>
        ))}
      </div>
      {ghost && ghostPiece && (
        <div className="ghost" style={{ left: ghost.x, top: ghost.y }}>
          <PieceArt type={ghostPiece.type} color={ghostPiece.color} />
        </div>
      )}
    </div>
  );
}
