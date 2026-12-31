import math, unittest
import numpy as np
from src.attractor_engine import SYSTEMS, integrate_trajectory, estimate_lyapunov


class TestAttractor(unittest.TestCase):
    def test_trajectories_finite(self):
        for name in SYSTEMS:
            tr = integrate_trajectory(name, steps=400)
            self.assertTrue(np.all(np.isfinite(tr)))
            lyap = estimate_lyapunov(name, steps=600)
            self.assertTrue(math.isfinite(lyap))

    def test_invalid_eps(self):
        with self.assertRaises(ValueError):
            estimate_lyapunov("thomas", eps=0.0)
