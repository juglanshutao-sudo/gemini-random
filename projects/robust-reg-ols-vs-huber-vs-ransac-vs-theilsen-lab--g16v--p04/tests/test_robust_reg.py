import sys
from pathlib import Path
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from robust_reg import fit_ols, fit_huber_irls, fit_ransac, fit_theil_sen, generate_contaminated_data


class TestRobustReg(unittest.TestCase):
    def test_huber_and_theilsen_beat_ols_on_vertical_outliers(self):
        X, y, tw, _ = generate_contaminated_data("y_outliers", n=240, d=3, seed=55)
        e_ols = float(np.linalg.norm(fit_ols(X, y)[0] - tw))
        e_hub = float(np.linalg.norm(fit_huber_irls(X, y)[0] - tw))
        e_ts = float(np.linalg.norm(fit_theil_sen(X, y, seed=55)[0] - tw))
        self.assertLess(e_hub, e_ols * 0.25)
        self.assertLess(e_ts, e_ols * 0.25)

    def test_data_driven_ransac_survives_bad_leverage_while_ols_and_huber_degrade(self):
        X, y, tw, _ = generate_contaminated_data("bad_leverage", n=240, d=3, seed=66)
        e_ols = float(np.linalg.norm(fit_ols(X, y)[0] - tw))
        e_hub = float(np.linalg.norm(fit_huber_irls(X, y)[0] - tw))
        e_ran = float(np.linalg.norm(fit_ransac(X, y, resid_thresh=None, seed=66)[0] - tw))
        self.assertLess(e_ran, 0.35)
        self.assertGreater(e_ols, 1.5)
        self.assertGreater(e_hub, 1.5)

    def test_theil_sen_1d_constant_x_and_small_scale_no_nan(self):
        X_const = np.ones((10, 1))
        y_vals = np.linspace(1.0, 10.0, 10)
        w, b = fit_theil_sen(X_const, y_vals)
        self.assertTrue(np.all(np.isfinite(w)) and np.isfinite(b))
        # Tiny feature scale should not degenerate due to determinant underflow
        rng = np.random.default_rng(9)
        Xs = rng.normal(0.0, 1e-4, size=(60, 3))
        ys = Xs @ np.array([2.0, -1.0, 0.5]) + 1.0
        ws, bs = fit_theil_sen(Xs, ys, seed=9)
        self.assertLess(float(np.linalg.norm(ws - np.array([2.0, -1.0, 0.5]))), 1e-4)

    def test_ransac_small_n_guard(self):
        X = np.array([[1.0, 2.0], [3.0, 4.0]])
        y = np.array([1.0, 2.0])
        w, b = fit_ransac(X, y, seed=1)
        self.assertTrue(np.all(np.isfinite(w)) and np.isfinite(b))


if __name__ == "__main__":
    unittest.main()
