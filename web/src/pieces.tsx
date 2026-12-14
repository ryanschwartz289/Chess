import type { Color, PieceType } from "./types";

// Staunton pieces by Colin M.L. Burnett (Cburnett), Wikimedia Commons / Lichess.
// Licensed CC BY-SA 3.0. https://creativecommons.org/licenses/by-sa/3.0/

const LETTER: Record<PieceType, string> = {
  k: "K",
  q: "Q",
  r: "R",
  b: "B",
  n: "N",
  p: "P",
};

export function PieceArt({
  type,
  color,
  className,
}: {
  type: PieceType;
  color: Color;
  className?: string;
}) {
  return (
    <img
      src={`/pieces/${color}${LETTER[type]}.svg`}
      alt=""
      draggable={false}
      className={className ?? "piece-svg"}
    />
  );
}
