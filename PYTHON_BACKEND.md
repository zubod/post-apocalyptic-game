# Python backend foundation

The game remains a browser game: HTML/CSS/JavaScript render the world and handle
mobile input on iPhone. Python is being introduced incrementally as a stateless
gameplay API.

## Current scope

- `backend/simulation.py`: deterministic horizontal movement and ground/jump
  physics, with a 50 ms maximum simulation step.
- `backend/main.py`: FastAPI app for local development.
- `backend/vercel_handlers.py`: dependency-free HTTP handlers for Vercel.
- `backend/visuals.py`: shared environment palette, material colors, and rendering profile used by the browser renderer.
- `api/health.py`, `api/rules.py`, `api/simulate/step.py`, and `api/visuals.py`: Vercel file-based
  Python Functions at `/api/health`, `/api/rules`, `/api/simulate/step`, and
  `/api/visuals`.
- `backend/test_simulation.py` and `backend/test_vercel_handlers.py`:
  simulation and HTTP regression tests.

The browser now probes the same-origin Python health/rules/visual-profile endpoints and runs
low-frequency movement parity checks in shadow mode while outdoors. Python
results are compared with the browser's local calculation; they do not control
the character yet. If the API is missing or unreachable (including when the
HTML is opened directly as a local file), the game remains fully playable in
local JavaScript mode.

Terrain collision, bunker tile mining, building, NPC behavior, audio, rendering,
and localStorage saves remain browser-owned for now. This is intentionally not
a completed migration.

## Run locally

Python 3.10+ is recommended.

```bash
python -m pip install -r backend/requirements.txt
python -m unittest discover -s backend -p 'test_*.py' -v
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

Then open `http://127.0.0.1:8000/docs` to inspect the API.

## API

- `GET /health`
- `GET /rules`
- `POST /simulate/step`
- `GET /visuals` — shared color palette and renderer settings

Example request:

```json
{
  "state": {"x": 100, "y": 428, "vx": 0, "vy": 0, "on_ground": true},
  "controls": {"axis": 1, "jump": false},
  "rules": {"width": 2700, "ground_y": 470},
  "dt": 0.0167
}
```

## Next migration steps

1. Publish a Preview and verify all three `/api/*` endpoints on the deployed
   origin.
2. Collect shadow parity results from real iPhone browser sessions.
3. Move terrain collision and interaction rules only after parity tests pass.
4. Choose durable storage before moving saves or NPC/world state server-side.
   Do not rely on process memory for persistent player saves on serverless hosts.

No production deployment or `main` changes are part of this foundation commit.
