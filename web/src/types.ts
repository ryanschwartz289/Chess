export type PieceType = "p" | "n" | "b" | "r" | "q" | "k";
export type Color = "w" | "b";

export type Piece = {
  square: string;
  color: Color;
  type: PieceType;
};

export type Notice = {
  level: "info" | "todo" | "error";
  text: string;
};

export type GameState = {
  fen: string;
  opening: string | null;
  turn: Color;
  in_check: boolean | null;
  result: "1-0" | "0-1" | "1/2-1/2" | null;
  result_detail: "checkmate" | "stalemate" | null;
  rules_error: string | null;
  last_move: { from: string; to: string } | null;
  history: HistoryMove[];
  pieces: Piece[];
  notice: Notice | null;
  promotion_required: boolean;
  promotion_from: string | null;
  promotion_to: string | null;
};

export type HistoryMove = {
  piece: PieceType;
  to: string;
  capture: boolean;
  file: string;
  rank: string;
  promotion: PieceType | null;
  suffix: "" | "+" | "#";
  castle: "K" | "Q" | null;
};

export type LegalMove = {
  from: string;
  to: string;
  promotion: PieceType | null;
  uci: string;
};

export type SelectResult = {
  moves: LegalMove[];
  selectable: boolean;
  notice: Notice | null;
};

export type ChecklistItem = {
  id: string;
  title: string;
  where: string;
  state: "todo" | "ready" | "error";
  detail: string;
};
