import sys
from pathlib import Path
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from attractor_engine import estimate_lyapunov, iterate_attractor, log_density_histogram


class TestAttractorEngine(unittest.TestCase):
    def test_clifford_chaotic_lyapunov_positive(self):
        lyap = estimate_lyapunov("clifford", (-1.4, 1.6, 1.0, 0.7), steps=3000)
        self.assertGreater(lyap, 0.05)

    def test_dejong_and_gumowski_density(self):
        xs, ys = iterate_attractor("dejong", (1.4, -2.3, 2.4, -2.1), steps=10000)
        hist = log_density_histogram(xs, ys, bins=64)
        self.assertEqual(hist.shape, (64, 64))
        self.assertAlmostEqual(float(np.max(hist)), 1.0, places=6)

        gx, gy = iterate_attractor("gumowski_mira", (-0.48, 0.008, 0.05, 0.0), steps=5000)
        self.assertTrue(np.all(np.isfinite(gx)) and np.all(np.isfinite(gy)))


if __name__ == "__main__":
    unittest.main()
