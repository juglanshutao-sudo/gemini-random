import unittest
import numpy as np
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from gp_solvers import (
    exact_gp_predict,
    nystrom_gp_predict,
    rff_gp_predict,
    local_knn_gp_predict,
    gaussian_nll,
    make_friedman_5d,
)


class TestGPSolvers(unittest.TestCase):
    def test_nystrom_full_rank_matches_exact_mean_and_var(self):
        rng = np.random.default_rng(7)
        X_tr = rng.uniform(-2, 2, size=(50, 2))
        y_tr = np.sin(X_tr[:, 0]) + 0.3 * X_tr[:, 1]
        X_te = rng.uniform(-2, 2, size=(20, 2))
        m_ex, v_ex = exact_gp_predict(X_tr, y_tr, X_te, 1.0, 1.0, 0.05)
        m_ny, v_ny = nystrom_gp_predict(X_tr, y_tr, X_te, n_inducing=50, lengthscale=1.0, variance=1.0, noise_var=0.05, seed=0)
        self.assertLess(np.max(np.abs(m_ex - m_ny)), 1e-4)
        self.assertLess(np.max(np.abs(v_ex - v_ny)), 1e-3)

    def test_rff_and_knn_predictions_and_nll_on_noisy_target(self):
        X_tr, y_tr, X_te, y_lat, y_noisy = make_friedman_5d(300, 60, 0.2, 42)
        m_ex, v_ex = exact_gp_predict(X_tr, y_tr, X_te, 0.8, 1.0, 0.04)
        m_rf, v_rf = rff_gp_predict(X_tr, y_tr, X_te, n_features=256, lengthscale=0.8, variance=1.0, noise_var=0.04, seed=42)
        m_kn, v_kn = local_knn_gp_predict(X_tr, y_tr, X_te, k=30, lengthscale=0.8, variance=1.0, noise_var=0.04)
        self.assertTrue(np.all(v_rf > 0) and np.all(v_kn > 0))
        self.assertLess(np.sqrt(np.mean((m_rf - y_lat) ** 2)), 0.25)
        self.assertLess(gaussian_nll(y_noisy, m_ex, v_ex), gaussian_nll(y_noisy, m_kn, v_kn) + 0.2)

    def test_input_validation_guards(self):
        X_tr = np.ones((5, 2))
        y_tr = np.ones(5)
        X_te = np.ones((3, 2))
        with self.assertRaises(ValueError):
            exact_gp_predict(X_tr, y_tr, X_te, kernel="invalid_kernel")
        with self.assertRaises(ValueError):
            exact_gp_predict(X_tr, np.ones(4), X_te)
        with self.assertRaises(ValueError):
            gaussian_nll(np.zeros(3), np.zeros(3), np.array([0.1, 0.0, 0.2]))


if __name__ == "__main__":
    unittest.main()
