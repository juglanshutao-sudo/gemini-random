import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from gp_bo import ExactGP, acquire_ei, acquire_pi, acquire_thompson, acquire_ucb


class TestGPBOV2(unittest.TestCase):
    def test_normalized_noise_and_edge_cases(self):
        rng = np.random.default_rng(42)
        X = rng.uniform(0, 1, size=(12, 2))
        y = 100.0 * np.sum((X - 0.5) ** 2, axis=1) + 50.0  # Large y_std!
        gp = ExactGP(lengthscale=0.3, noise_var=0.01)
        gp.fit(X, y)
        mu, std = gp.predict(X)
        # With normalized noise_var, fit at observed points must be accurate (<0.5 on scale ~100)
        self.assertLess(float(np.max(np.abs(mu - y))), 0.5)
        self.assertTrue(np.all(acquire_pi(np.array([0.0]), np.array([0.0]), 0.0, xi=0.0) == 0.0))
        with self.assertRaises(ValueError):
            gp.fit(np.array([1.0, 2.0]), np.array([1.0, 2.0]))


if __name__ == "__main__":
    unittest.main()
