"""HTTP shell around one local game. The rules stay in engine/rules.py."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field

from engine.game import Game
from server.probes import checklist

app = FastAPI(title="Chess")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

game = Game.load()


class SelectIn(BaseModel):
    square: str


class MoveIn(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    from_square: str = Field(alias="from")
    to: str
    promotion: str | None = None


class FenIn(BaseModel):
    fen: str


@app.get("/api/health")
def health() -> dict:
    return {"ok": True}


@app.get("/api/game")
def get_game() -> dict:
    return game.snapshot()


@app.get("/api/checklist")
def get_checklist() -> dict:
    return checklist()


@app.post("/api/select")
def select(body: SelectIn) -> dict:
    return game.select(body.square)


@app.post("/api/move")
def move(body: MoveIn) -> dict:
    return game.play(body.from_square, body.to, body.promotion)


@app.post("/api/undo")
def undo() -> dict:
    return game.undo()


@app.post("/api/reset")
def reset() -> dict:
    return game.reset()


@app.post("/api/fen")
def load_fen(body: FenIn) -> dict:
    return game.load_fen(body.fen)


@app.post("/api/engine")
def engine_move() -> dict:
    return game.engine_move()
