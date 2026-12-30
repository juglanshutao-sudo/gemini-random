import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from gp_bo import ExactGP, acquire_ei, acquire_pi, acquire_thompson, acquire_ucb


class TestGPBO(unittest.TestCase):
    def test_gp_interpolation_and_acquisitions(self):
        rng = np.random.default_rng(42)
        X = rng.uniform(0, 1, size=(12, 2))
        y = np.sum((X - 0.5) ** 2, axis=1)
        gp = ExactGP(lengthscale=0.3, noise_var=1e-6)
        gp.fit(X, y)
        mu, std = gp.predict(X)
        self.assertLess(float(np.max(np.abs(mu - y))), 1e-2)
        self.assertTrue(np.all(std >= 0))

        Xc = rng.uniform(0, 1, size=(32, 2))
        muc, stdc = gp.predict(Xc)
        self.assertTrue(np.all(acquire_ei(muc, stdc, float(np.min(y))) >= 0))
        pi = acquire_pi(muc, stdc, float(np.min(y)))
        self.assertTrue(np.all((pi >= 0) & (pi <= 1)))
        self.assertEqual(acquire_ucb(muc, stdc).shape, (32,))
        self.assertEqual(acquire_thompson(gp, Xc, rng).shape, (32,))


if __name__ == "__main__":
    unittest.main()
