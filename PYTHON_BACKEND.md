# Python backend foundation

The game remains a browser game: HTML/CSS/JavaScript render the world and handle
mobile input on iPhone. Python is being introduced incrementally as a stateless
gameplay API.

## Current scope

- `backend/simulation.py`: deterministic horizontal movement and ground/jump
  physics, with a 50 ms maximum simulation step.
- `backend/main.py`: FastAPI health, rules, and simulation endpoints.
- `backend/test_simulation.py`: standard-library regression tests.

This is a foundation, not a completed migration. The existing browser client is
not yet calling this API. Its terrain collision, bunker tile mining, building,
NPC behavior, audio, rendering, and localStorage save remain unchanged and
browser-owned for now.

## Run locally

Python 3.10+ is recommended.

```bash
python -m pip install -r requirements.txt
python -m unittest backend.test_simulation -v
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

Then open `http://127.0.0.1:8000/docs` to inspect the API.

## API

- `GET /health`
- `GET /rules`
- `POST /simulate/step`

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

1. Run the tests and verify the API locally.
2. Add the Python API route to the Vercel deployment without changing the
   existing static game route.
3. Add a feature-flagged browser adapter and compare server results against the
   current JavaScript movement for identical inputs.
4. Move terrain collision and interaction rules only after parity tests pass.
5. Choose durable storage before moving saves or NPC/world state server-side.
   Do not rely on process memory for persistent player saves on serverless hosts.

No production deployment or `main` changes are part of this foundation commit.
