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

    def test_input_validation(self):
        with self.assertRaises(ValueError):
            integrate_trajectory("thomas", steps=0)
        with self.assertRaises(ValueError):
            integrate_trajectory("thomas", steps=10, dt=float("nan"))
        with self.assertRaises(ValueError):
            estimate_lyapunov("unknown")
        with self.assertRaises(ValueError):
            estimate_lyapunov("thomas", eps=float("nan"))
