import unittest
import numpy as np
from src.chaotic_maps import iterate_henon, iterate_ikeda, integrate_arneodo, henon_lyapunov


class TestChaoticMaps(unittest.TestCase):
    def test_orbits_and_lyapunov(self):
        h = iterate_henon(2000)
        ik = iterate_ikeda(2000)
        ar = integrate_arneodo(1500)
        self.assertTrue(np.all(np.isfinite(h)) and np.all(np.isfinite(ik)) and np.all(np.isfinite(ar)))
        lam = henon_lyapunov()
        self.assertTrue(0.35 < lam < 0.48)

    def test_validation(self):
        with self.assertRaises(ValueError):
            iterate_henon(0)
        with self.assertRaises(ValueError):
            integrate_arneodo(100, dt=-0.01)
