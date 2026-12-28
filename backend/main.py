"""HTTP API for the browser-based survival game.

Run locally with: uvicorn backend.main:app --host 0.0.0.0 --port 8000
"""
from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict, Field

from backend.simulation import PlayerInput, PlayerState, WorldRules, step_player

app = FastAPI(
    title="ПЕПЕЛ — игровой сервер",
    version="0.1.0",
    description="Stateless gameplay API; browser rendering remains in the client.",
)


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class StateInput(StrictModel):
    x: float
    y: float
    vx: float = 0.0
    vy: float = 0.0
    on_ground: bool = True


class ControlsInput(StrictModel):
    axis: float = Field(default=0.0, ge=-1.0, le=1.0)
    jump: bool = False


class RulesInput(StrictModel):
    width: float = Field(default=2700.0, gt=22.0)
    ground_y: float = Field(default=470.0, gt=0.0)
    player_width: float = Field(default=22.0, gt=0.0)
    player_height: float = Field(default=42.0, gt=0.0)
    speed: float = Field(default=180.0, ge=0.0)
    gravity: float = Field(default=1050.0, ge=0.0)
    jump_velocity: float = Field(default=-410.0, le=0.0)


class StepRequest(StrictModel):
    state: StateInput
    controls: ControlsInput
    rules: RulesInput = Field(default_factory=RulesInput)
    dt: float = Field(default=1 / 60, ge=0.0, le=1.0)


@app.get("/health")
def health():
    return {"ok": True, "service": "pepel-game-api", "api_version": "0.1.0"}


@app.get("/rules")
def rules():
    return {
        "api_version": "0.1.0",
        "simulation": "player-ground-physics",
        "limits": {"max_dt_seconds": 0.05, "axis": [-1.0, 1.0]},
        "migration_status": "foundation-only",
    }


@app.post("/simulate/step")
def simulate_step(request: StepRequest):
    state = PlayerState(**request.state.model_dump())
    controls = PlayerInput(**request.controls.model_dump())
    world = WorldRules(**request.rules.model_dump())
    result = step_player(state, controls, world, request.dt)
    return {
        "state": {
            "x": result.x,
            "y": result.y,
            "vx": result.vx,
            "vy": result.vy,
            "on_ground": result.on_ground,
        }
    }
