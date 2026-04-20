"""Unit tests for Vision Parking geometry and state rules."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "03_CODE_PYTHON"))

from parking_demo.core import PassageCounter, PlaceMotion, PlaceState, inside_polygon, line_side


class TestVisionParkingPipeline(unittest.TestCase):
    def test_inside_polygon_geometry(self):
        square = [[0, 0], [100, 0], [100, 100], [0, 100]]
        self.assertTrue(inside_polygon((50, 50), square))
        self.assertTrue(inside_polygon((0, 50), square))
        self.assertFalse(inside_polygon((150, 50), square))

    def test_place_state_hysteresis(self):
        state = PlaceState(current="libre", candidate="libre", candidate_since=0.0)
        self.assertEqual(state.update("occupée", 2.0, stable_seconds=8.0), "libre")
        self.assertEqual(state.update("occupée", 10.0, stable_seconds=8.0), "occupée")

    def test_place_motion_stability(self):
        motion = PlaceMotion(window_seconds=2.0)
        self.assertIsNone(motion.update((100.0, 100.0), 0.0))
        self.assertEqual(motion.update((102.0, 101.0), 2.0), 0.0)

    def test_passage_counter_direction(self):
        self.assertEqual(line_side((50, 10), [0, 0], [100, 0]), 1)
        counter = PassageCounter(start=[0, 0], end=[100, 0], enter_side=1, cooldown_seconds=2.0)
        self.assertIsNone(counter.update(1, (50, -20), 0.0))
        self.assertEqual(counter.update(1, (50, 20), 1.0), "entrée")


if __name__ == "__main__":
    unittest.main()
