import os, sys, unittest
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from shap_engine import exact_shapley, kernel_shap, permutation_importance


class TestShapEngine(unittest.TestCase):
    def test_efficiency_dummy_and_exact_kernelshap_agreement(self):
        rng = np.random.default_rng(7)
        bg = rng.normal(0.0, 1.0, size=(80, 5))
        x = np.array([1.2, -0.8, 2.0, 0.5, 3.0])
        # Feature 4 is a pure dummy feature
        model = lambda X: 2.0 * X[:, 0] - 1.5 * X[:, 1] + 0.8 * X[:, 2] * X[:, 3]
        f0, phi_exact = exact_shapley(model, x, bg)
        f0_k, phi_kern = kernel_shap(model, x, bg, n_samples=256)
        fx = float(model(x.reshape(1, -1))[0])
        # Efficiency axiom
        self.assertAlmostEqual(f0 + float(np.sum(phi_exact)), fx, places=6)
        self.assertAlmostEqual(f0_k + float(np.sum(phi_kern)), fx, places=6)
        # Dummy axiom
        self.assertAlmostEqual(phi_exact[4], 0.0, places=6)
        # Exact KernelSHAP matches Exact Shapley when all 2^5-2 coalitions are evaluated
        self.assertTrue(np.allclose(phi_exact, phi_kern, atol=1e-6))

    def test_permutation_importance_ranks_signal_above_dummy(self):
        rng = np.random.default_rng(11)
        X = rng.normal(0.0, 1.0, size=(200, 4))
        model = lambda A: 3.0 * A[:, 0] + 0.5 * A[:, 1]
        y = model(X)
        imp = permutation_importance(model, X, y, n_repeats=8, seed=11)
        self.assertGreater(imp[0], imp[1])
        self.assertAlmostEqual(imp[3], 0.0, places=6)


    def test_single_feature_and_sampling_guards(self):
        bg = np.zeros((10, 1))
        f0, phi = kernel_shap(lambda A: 3.0 * A[:, 0], np.array([2.0]), bg)
        self.assertAlmostEqual(phi[0], 6.0, places=6)
        with self.assertRaises(ValueError):
            kernel_shap(lambda A: A.sum(axis=1), np.ones(4), np.zeros((5, 4)), n_samples=1)


if __name__ == "__main__":
    unittest.main()
