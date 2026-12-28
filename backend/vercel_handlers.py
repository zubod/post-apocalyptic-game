"""Standard-library HTTP handlers for Vercel's file-based Python Functions.

Keeping these handlers dependency-free prevents FastAPI framework auto-detection
from taking over the existing static HTML game deployment.
"""
from http.server import BaseHTTPRequestHandler
import json

from backend.simulation import PlayerInput, PlayerState, WorldRules, step_player


def _send_json(handler: BaseHTTPRequestHandler, status: int, payload: dict) -> None:
    body = json.dumps(payload, ensure_ascii=False, allow_nan=False).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Cache-Control", "no-store")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        _send_json(self, 200, {
            "ok": True,
            "service": "pepel-game-api",
            "api_version": "0.1.0",
        })


class RulesHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        _send_json(self, 200, {
            "api_version": "0.1.0",
            "simulation": "player-ground-physics",
            "limits": {"max_dt_seconds": 0.05, "axis": [-1.0, 1.0]},
            "migration_status": "shadow-validation",
        })


class VisualsHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        from backend.visuals import get_visual_profile
        _send_json(self, 200, get_visual_profile())


class SimulationHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 8192:
                return _send_json(self, 413, {"error": "Request body must be 1..8192 bytes"})
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict):
                return _send_json(self, 400, {"error": "JSON object required"})

            state_data = payload["state"]
            controls_data = payload["controls"]
            rules_data = payload.get("rules", {})
            dt = float(payload.get("dt", 1 / 60))
            if not all(isinstance(v, dict) for v in (state_data, controls_data, rules_data)):
                return _send_json(self, 400, {"error": "state, controls and rules must be objects"})

            state = PlayerState(
                x=float(state_data["x"]),
                y=float(state_data["y"]),
                vx=float(state_data.get("vx", 0)),
                vy=float(state_data.get("vy", 0)),
                on_ground=bool(state_data.get("on_ground", True)),
            )
            controls = PlayerInput(
                axis=float(controls_data.get("axis", 0)),
                jump=bool(controls_data.get("jump", False)),
            )
            rules = WorldRules(
                width=float(rules_data.get("width", 2700)),
                ground_y=float(rules_data.get("ground_y", 470)),
                player_width=float(rules_data.get("player_width", 22)),
                player_height=float(rules_data.get("player_height", 42)),
                speed=float(rules_data.get("speed", 180)),
                gravity=float(rules_data.get("gravity", 1050)),
                jump_velocity=float(rules_data.get("jump_velocity", -410)),
            )
            if not -1 <= controls.axis <= 1:
                return _send_json(self, 422, {"error": "axis must be between -1 and 1"})
            if not 0 <= dt <= 1:
                return _send_json(self, 422, {"error": "dt must be between 0 and 1"})

            result = step_player(state, controls, rules, dt)
            return _send_json(self, 200, {
                "state": {
                    "x": result.x,
                    "y": result.y,
                    "vx": result.vx,
                    "vy": result.vy,
                    "on_ground": result.on_ground,
                }
            })
        except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
            return _send_json(self, 400, {"error": "Invalid simulation payload", "detail": str(exc)})

    def do_GET(self):
        _send_json(self, 405, {"error": "POST required"})


handler_health = HealthHandler
handler_rules = RulesHandler
handler_simulation = SimulationHandler
handler_visuals = VisualsHandler
