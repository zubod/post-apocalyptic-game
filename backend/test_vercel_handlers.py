"""HTTP-level regression tests for the dependency-free Vercel handlers."""
from http.server import HTTPServer
import json
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from backend.vercel_handlers import HealthHandler, RulesHandler, SimulationHandler, VisualsHandler


class VercelHandlerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servers = []
        cls.threads = []
        cls.urls = {}
        for name, handler in (
            ("health", HealthHandler),
            ("rules", RulesHandler),
            ("step", SimulationHandler),
            ("visuals", VisualsHandler),
        ):
            server = HTTPServer(("127.0.0.1", 0), handler)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            cls.servers.append(server)
            cls.threads.append(thread)
            cls.urls[name] = f"http://127.0.0.1:{server.server_port}"

    @classmethod
    def tearDownClass(cls):
        for server in cls.servers:
            server.shutdown()
            server.server_close()
        for thread in cls.threads:
            thread.join(timeout=2)

    def test_health(self):
        with urlopen(self.urls["health"]) as response:
            payload = json.load(response)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["service"], "pepel-game-api")

    def test_rules(self):
        with urlopen(self.urls["rules"]) as response:
            payload = json.load(response)
        self.assertEqual(payload["simulation"], "player-ground-physics")

    def test_visual_profile(self):
        with urlopen(self.urls["visuals"]) as response:
            payload = json.load(response)
        self.assertEqual(payload["version"], "0.2.0")
        self.assertIn("quartz", payload["materials"])
        self.assertEqual(payload["rendering"]["parallax_layers"], 3)

    def test_simulation_step(self):
        body = {
            "state": {"x": 100, "y": 428, "vx": 0, "vy": 0, "on_ground": True},
            "controls": {"axis": 1, "jump": False},
            "rules": {"width": 1000, "ground_y": 470},
            "dt": 1 / 60,
        }
        request = Request(
            self.urls["step"],
            data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(request) as response:
            payload = json.load(response)
        self.assertAlmostEqual(payload["state"]["x"], 100.4027777778)
        self.assertEqual(payload["state"]["on_ground"], True)

    def test_rejects_out_of_range_axis(self):
        body = {
            "state": {"x": 100, "y": 428},
            "controls": {"axis": 2},
            "dt": 1 / 60,
        }
        request = Request(
            self.urls["step"],
            data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.assertRaises(HTTPError) as caught:
            urlopen(request)
        self.assertEqual(caught.exception.code, 422)


if __name__ == "__main__":
    unittest.main()
