import unittest
import numpy as np
from src.symplectic_maps import chirikov_orbit, chirikov_jacobian_det, tinkerbell_orbit, lozi_orbit


class TestSymplecticMaps(unittest.TestCase):
    def test_orbits_and_area_preservation(self):
        orb = chirikov_orbit(1.0, 0.5, K=0.9716, steps=200)
        self.assertEqual(orb.shape, (200, 2))
        self.assertAlmostEqual(chirikov_jacobian_det(0.7, 1.2), 1.0, places=12)
        self.assertGreater(len(tinkerbell_orbit(steps=500)), 400)
        self.assertGreater(len(lozi_orbit(steps=500)), 400)

    def test_r5_finiteness_and_lozi_yn_guard(self):
        with self.assertRaises(ValueError):
            chirikov_orbit(float("nan"), 0.0, steps=5)
        with self.assertRaises(ValueError):
            chirikov_jacobian_det(float("nan"))
        with self.assertRaises(ValueError):
            chirikov_orbit(0.1, 0.2, steps=True)
        # Lozi yn divergence guard
        pts = lozi_orbit(1e5, 0.0, a=0.0, b=1e2, steps=5)
        self.assertEqual(len(pts), 0)


if __name__ == "__main__":
    unittest.main()
