import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from attractors import integrate_attractor, estimate_lyapunov


class TestAttractors(unittest.TestCase):
    def test_lorenz_and_rossler_positive_lyapunov(self):
        tr = integrate_attractor("lorenz", steps=1000, dt=0.01)
        self.assertTrue(np.all(np.isfinite(tr)))
        lam_l = estimate_lyapunov("lorenz", dt=0.01, steps=4000)
        lam_r = estimate_lyapunov("rossler", dt=0.02, steps=4000)
        # Canonical Lorenz lambda_1 ~ 0.9056, Rossler ~ 0.0714
        self.assertGreater(lam_l, 0.5)
        self.assertLess(lam_l, 1.4)
        self.assertGreater(lam_r, 0.02)


if __name__ == "__main__":
    unittest.main()
