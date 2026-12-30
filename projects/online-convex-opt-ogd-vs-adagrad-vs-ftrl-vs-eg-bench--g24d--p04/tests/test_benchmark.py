import unittest
import numpy as np
from src.benchmark import project_simplex, generate_loss_sequence, run_ogd, run_adagrad, run_ftrl_proximal, run_exponentiated_gradient


class TestOCOBenchmark(unittest.TestCase):
    def test_simplex_projection_properties(self):
        v = np.array([0.8, -0.4, 1.2, 0.1])
        p = project_simplex(v)
        self.assertAlmostEqual(float(np.sum(p)), 1.0, places=6)
        self.assertTrue(np.all(p >= -1e-12))

    def test_sublinear_regret_all_algorithms(self):
        rng = np.random.default_rng(17)
        T, d = 400, 16
        L = generate_loss_sequence(T, d, "heteroscedastic_features", rng)
        best = float(np.min(np.sum(L, axis=0)))
        for name, fn in [("OGD", run_ogd), ("AdaGrad", run_adagrad), ("FTRL", run_ftrl_proximal), ("EG", run_exponentiated_gradient)]:
            regret = float(np.sum(fn(L))) - best
            self.assertLess(regret / T, 0.08, f"{name} avg regret too high: {regret / T}")


if __name__ == "__main__":
    unittest.main()
