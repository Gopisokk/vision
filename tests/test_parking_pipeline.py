"""
Tests unitaires et de cohérence pour Vision Parking.
Vérifie la validité des coordonnées géométriques, les règles temporelles, l'intégrité des résultats et l'interface web.
"""

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "03_CODE_PYTHON"))

from parking_demo.core import PassageCounter, PlaceMotion, PlaceState, inside_polygon, line_side


class TestVisionParkingPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = ROOT
        cls.places_file = cls.root / "02_POLYGONES" / "places_18.json"
        cls.results_file = cls.root / "05_RESULTATS_DEMO" / "resultats.json"
        cls.web_index = cls.root / "04_INTERFACE_WEB" / "index.html"

    def test_places_18_file_exists_and_valid(self):
        """Vérifie que le fichier de calibrage des 18 places existe et contient du JSON valide."""
        self.assertTrue(self.places_file.is_file(), f"Fichier introuvable: {self.places_file}")
        with open(self.places_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        self.assertIn("places", data)
        places = data["places"]
        self.assertEqual(len(places), 18, "Le parking IP7 doit contenir exactement 18 places calibrées.")

        for idx, place in enumerate(places):
            self.assertIn("id", place)
            self.assertIn("polygon", place)
            polygon = place["polygon"]
            self.assertGreaterEqual(len(polygon), 3, f"La place #{idx} doit être un polygone d'au moins 3 sommets.")
            for pt in polygon:
                self.assertIsInstance(pt[0], (int, float))
                self.assertIsInstance(pt[1], (int, float))

    def test_results_demo_data_integrity(self):
        """Vérifie l'intégrité de la structure des résultats précalculés pour le dashboard."""
        self.assertTrue(self.results_file.is_file(), f"Fichier introuvable: {self.results_file}")
        with open(self.results_file, "r", encoding="utf-8") as f:
            results = json.load(f)

        self.assertIn("source_name", results)
        self.assertIn("duration_seconds", results)
        self.assertIn("processed_frames", results)
        self.assertIn("places", results)
        self.assertEqual(len(results["places"]), 18)
        self.assertIn("samples", results)
        self.assertGreater(len(results["samples"]), 0, "Les résultats doivent contenir des échantillons temporels.")

    def test_web_interface_exists(self):
        """Vérifie que le dashboard de supervision web est présent et contient les conteneurs requis."""
        self.assertTrue(self.web_index.is_file())
        content = self.web_index.read_text(encoding="utf-8")
        self.assertIn("Vision Parking", content)
        self.assertIn("topdown", content)
        self.assertIn("video", content)

    def test_inside_polygon_geometry(self):
        """Vérifie les tests d'inclusion de points dans un polygone."""
        square = [[0, 0], [100, 0], [100, 100], [0, 100]]
        self.assertTrue(inside_polygon((50, 50), square))
        self.assertTrue(inside_polygon((0, 50), square))
        self.assertFalse(inside_polygon((150, 50), square))

    def test_place_state_hysteresis(self):
        """Vérifie la règle de confirmation temporelle avant changement d'état."""
        state = PlaceState(current="libre", candidate="libre", candidate_since=0.0)
        self.assertEqual(state.update("occupée", 2.0, stable_seconds=8.0), "libre")
        self.assertEqual(state.update("occupée", 9.5, stable_seconds=8.0), "libre")
        self.assertEqual(state.update("occupée", 10.0, stable_seconds=8.0), "occupée")

    def test_place_motion_stability(self):
        """Vérifie la détection d'immobilité dans la fenêtre de tolérance."""
        motion = PlaceMotion(window_seconds=2.0)
        self.assertIsNone(motion.update((100.0, 100.0), 0.0))
        self.assertIsNone(motion.update((102.0, 101.0), 1.0))
        self.assertEqual(motion.update((103.0, 102.0), 2.0), 0.0)
        self.assertIsNone(motion.update((130.0, 102.0), 2.5))

    def test_passage_counter_direction(self):
        """Vérifie le comptage directionnel avec temporisation."""
        self.assertEqual(line_side((50, 10), [0, 0], [100, 0]), 1)
        counter = PassageCounter(start=[0, 0], end=[100, 0], enter_side=1, cooldown_seconds=2.0)
        self.assertIsNone(counter.update(1, (50, -20), 0.0))
        self.assertEqual(counter.update(1, (50, 20), 1.0), "entrée")
        self.assertEqual(counter.entries, 1)
        self.assertEqual(counter.exits, 0)


if __name__ == "__main__":
    unittest.main()
