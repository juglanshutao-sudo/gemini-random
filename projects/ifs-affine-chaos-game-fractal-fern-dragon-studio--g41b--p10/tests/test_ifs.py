import unittest
import numpy as np
from src.ifs_fractal import sample_ifs


class TestIFS(unittest.TestCase):
    def test_presets_finite_and_bounded(self):
        for p in ("fern", "sierpinski", "dragon"):
            pts = sample_ifs(p, n_points=1000, seed=0)
            self.assertEqual(pts.shape, (1000, 2))
            self.assertTrue(np.isfinite(pts).all())


if __name__ == "__main__":
    unittest.main()
