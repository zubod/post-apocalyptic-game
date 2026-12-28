"""Standard-library tests for the extracted movement rules."""
import unittest

from backend.simulation import PlayerInput, PlayerState, WorldRules, step_player


class PlayerSimulationTests(unittest.TestCase):
    def setUp(self):
        self.rules = WorldRules(width=1000, ground_y=470)

    def test_moves_right(self):
        result = step_player(
            PlayerState(x=100, y=428), PlayerInput(axis=1), self.rules, 1 / 60
        )
        self.assertAlmostEqual(result.x, 100 + (1450 / 60) / 60)
        self.assertAlmostEqual(result.vx, 1450 / 60)

    def test_clamps_world_edge(self):
        result = step_player(
            PlayerState(x=990, y=428), PlayerInput(axis=1), self.rules, 1 / 60
        )
        self.assertEqual(result.x, 978)

    def test_clamps_left_edge_to_gameplay_margin(self):
        result = step_player(
            PlayerState(x=9, y=428), PlayerInput(axis=-1), self.rules, 1 / 60
        )
        self.assertAlmostEqual(result.x, 8.5972222222)

    def test_rejects_too_narrow_world(self):
        with self.assertRaises(ValueError):
            step_player(
                PlayerState(x=10, y=428), PlayerInput(),
                WorldRules(width=25), 1 / 60
            )

    def test_jump_leaves_ground(self):
        result = step_player(
            PlayerState(x=100, y=428, on_ground=True),
            PlayerInput(jump=True), self.rules, 1 / 60
        )
        self.assertLess(result.y, 428)
        self.assertFalse(result.on_ground)

    def test_lands_on_ground(self):
        result = step_player(
            PlayerState(x=100, y=450, vy=300, on_ground=False),
            PlayerInput(), self.rules, 1 / 60
        )
        self.assertEqual(result.y, 428)
        self.assertEqual(result.vy, 0)
        self.assertTrue(result.on_ground)

    def test_large_delta_is_clamped(self):
        normal = step_player(
            PlayerState(x=100, y=428), PlayerInput(axis=1), self.rules, 0.05
        )
        delayed = step_player(
            PlayerState(x=100, y=428), PlayerInput(axis=1), self.rules, 2.0
        )
        self.assertEqual(normal, delayed)

    def test_rejects_non_finite_values(self):
        with self.assertRaises(ValueError):
            step_player(
                PlayerState(x=float("nan"), y=428),
                PlayerInput(), self.rules, 1 / 60
            )


if __name__ == "__main__":
    unittest.main()
