import unittest
import numpy as np
from src.chaotic_maps import iterate_henon, iterate_ikeda, integrate_arneodo, henon_lyapunov


class TestChaoticMaps(unittest.TestCase):
    def test_orbits_and_lyapunov(self):
        h = iterate_henon(2000)
        ik = iterate_ikeda(2000)
        ar = integrate_arneodo(1500)
        self.assertTrue(np.all(np.isfinite(h)) and np.all(np.isfinite(ik)) and np.all(np.isfinite(ar)))
        self.assertTrue(0.35 < henon_lyapunov() < 0.48)

    def test_r5_validation(self):
        with self.assertRaises(ValueError):
            henon_lyapunov(steps=0)
        with self.assertRaises(ValueError):
            iterate_ikeda(steps=10, u=1e200, x0=1.0, y0=1.0)
        with self.assertRaises(ValueError):
            integrate_arneodo(10, a=float("nan"))
