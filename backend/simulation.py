"""Deterministic, stateless player-step simulation.

This is the first extracted gameplay rule. It intentionally models only
horizontal movement and ground/jump physics; terrain collision, mining,
NPC decisions and persistence remain in the browser until migrated and tested.
"""
from dataclasses import dataclass
import math


@dataclass(frozen=True)
class PlayerState:
    x: float
    y: float
    vx: float = 0.0
    vy: float = 0.0
    on_ground: bool = True


@dataclass(frozen=True)
class PlayerInput:
    axis: float = 0.0
    jump: bool = False


@dataclass(frozen=True)
class WorldRules:
    width: float = 2700.0
    ground_y: float = 470.0
    player_width: float = 22.0
    player_height: float = 42.0
    speed: float = 180.0
    acceleration: float = 1450.0
    friction: float = 1850.0
    gravity: float = 1050.0
    jump_velocity: float = -410.0


def _finite(*values: float) -> bool:
    return all(math.isfinite(value) for value in values)


def step_player(
    state: PlayerState,
    controls: PlayerInput,
    rules: WorldRules,
    dt: float,
) -> PlayerState:
    """Advance one deterministic simulation step.

    dt is clamped to 50 ms to avoid large physics jumps after a suspended tab.
    """
    if not _finite(
        state.x, state.y, state.vx, state.vy, controls.axis, dt,
        rules.width, rules.ground_y, rules.player_width, rules.player_height,
        rules.speed, rules.acceleration, rules.friction, rules.gravity, rules.jump_velocity,
    ):
        raise ValueError("Simulation values must be finite")
    if rules.width <= rules.player_width + 8.0 or rules.player_height <= 0:
        raise ValueError("Invalid world dimensions")

    dt = min(max(dt, 0.0), 0.05)
    axis = min(max(controls.axis, -1.0), 1.0)
    if axis:
        vx = state.vx + axis * rules.acceleration * dt
        vx = min(max(vx, -rules.speed), rules.speed)
    else:
        drag = rules.friction * dt
        vx = 0.0 if abs(state.vx) <= drag else state.vx - math.copysign(drag, state.vx)
    x = min(max(state.x + vx * dt, 8.0), rules.width - rules.player_width)

    vy = state.vy
    on_ground = state.on_ground
    if controls.jump and on_ground:
        vy = rules.jump_velocity
        on_ground = False

    vy += rules.gravity * dt
    y = state.y + vy * dt
    floor_y = rules.ground_y - rules.player_height
    if y >= floor_y:
        y = floor_y
        vy = 0.0
        on_ground = True
    else:
        on_ground = False

    return PlayerState(x=x, y=y, vx=vx, vy=vy, on_ground=on_ground)
