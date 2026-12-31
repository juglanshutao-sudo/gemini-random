import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from ifs_fractal import PRESETS, chaos_game, validate_rules


class TestIFS(unittest.TestCase):
    def test_presets_and_reproducibility(self):
        for name in PRESETS:
            pts1 = chaos_game(name, n_points=500, burn_in=20, seed=7)
            pts2 = chaos_game(name, n_points=500, burn_in=20, seed=7)
            self.assertEqual(pts1.shape, (500, 2))
            self.assertTrue(np.array_equal(pts1, pts2))
            self.assertTrue(np.all(np.isfinite(pts1)))

    def test_edge_cases_and_validation(self):
        self.assertEqual(chaos_game("sierpinski", n_points=1, burn_in=0, seed=1).shape, (1, 2))
        with self.assertRaises(ValueError):
            chaos_game("unknown")
        with self.assertRaises(ValueError):
            validate_rules([(1.0, 2.0, 0.0, 0.0, 2.0, 0.0, 0.0)])


if __name__ == "__main__":
    unittest.main()
