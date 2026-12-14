import type { ChecklistItem, GameState, SelectResult } from "./types";

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || `Request failed (${response.status})`);
  }
  return response.json() as Promise<T>;
}

export function fetchGame(): Promise<GameState> {
  return request("/api/game");
}

export function fetchChecklist(): Promise<{ items: ChecklistItem[] }> {
  return request("/api/checklist");
}

export function selectSquare(square: string): Promise<SelectResult> {
  return request("/api/select", {
    method: "POST",
    body: JSON.stringify({ square }),
  });
}

export function playMove(from: string, to: string, promotion?: string): Promise<GameState> {
  return request("/api/move", {
    method: "POST",
    body: JSON.stringify({ from, to, promotion: promotion ?? null }),
  });
}

export function resetGame(): Promise<GameState> {
  return request("/api/reset", { method: "POST" });
}

export function undoMove(): Promise<GameState> {
  return request("/api/undo", { method: "POST" });
}

export function loadFen(fen: string): Promise<GameState> {
  return request("/api/fen", { method: "POST", body: JSON.stringify({ fen }) });
}

export function engineMove(): Promise<GameState> {
  return request("/api/engine", { method: "POST" });
}
