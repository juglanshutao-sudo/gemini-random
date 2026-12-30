import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from gp_solvers import (
    exact_gp_predict,
    nystrom_gp_predict,
    rff_gp_predict,
    local_knn_gp_predict,
    gaussian_nll,
    make_gp_dataset,
)


class TestGPSolvers(unittest.TestCase):
    def test_nystrom_full_rank_matches_exact_gp(self):
        X_tr, y_tr, X_te, _, nvar = make_gp_dataset("smooth_1d", 40, 20, seed=1)
        m_ex, v_ex = exact_gp_predict(X_tr, y_tr, X_te, lengthscale=1.0, noise_var=nvar)
        m_ny, v_ny = nystrom_gp_predict(X_tr, y_tr, X_te, n_inducing=40, lengthscale=1.0, noise_var=nvar, seed=1)
        self.assertLess(float(np.max(np.abs(m_ex - m_ny))), 1e-4)
        self.assertLess(float(np.max(np.abs(v_ex - v_ny))), 1e-3)

    def test_all_methods_accurate_on_smooth_1d(self):
        X_tr, y_tr, X_te, y_te, nvar = make_gp_dataset("smooth_1d", 120, 60, seed=2)
        for fn in [
            lambda: exact_gp_predict(X_tr, y_tr, X_te, lengthscale=0.8, noise_var=nvar),
            lambda: nystrom_gp_predict(X_tr, y_tr, X_te, n_inducing=40, lengthscale=0.8, noise_var=nvar, seed=2),
            lambda: rff_gp_predict(X_tr, y_tr, X_te, n_features=128, lengthscale=0.8, noise_var=nvar, seed=2),
            lambda: local_knn_gp_predict(X_tr, y_tr, X_te, k=25, lengthscale=0.8, noise_var=nvar),
        ]:
            m, v = fn()
            rmse = float(np.sqrt(np.mean((m - y_te) ** 2)))
            self.assertLess(rmse, 0.25)
            self.assertTrue(np.all(v > 0))
            self.assertTrue(np.isfinite(gaussian_nll(y_te, m, v)))

    def test_input_guards(self):
        X = np.zeros((10, 2))
        y = np.zeros(10)
        with self.assertRaises(ValueError):
            exact_gp_predict(X, y, X, noise_var=0.0)
        with self.assertRaises(ValueError):
            nystrom_gp_predict(X, y, X, n_inducing=0)
        with self.assertRaises(ValueError):
            rff_gp_predict(X, y, X, n_features=0)
        with self.assertRaises(ValueError):
            local_knn_gp_predict(X, y, X, k=1)


if __name__ == "__main__":
    unittest.main()
