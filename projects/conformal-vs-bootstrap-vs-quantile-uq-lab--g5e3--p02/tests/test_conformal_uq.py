import unittest
import sys
import pathlib
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from conformal_uq import SplitConformalRegressor, ConformalizedQuantileRegressor, ResidualBootstrapRegressor, evaluate_intervals


class TestConformalUQ(unittest.TestCase):
    def test_split_conformal_coverage_homoscedastic(self):
        rng = np.random.default_rng(7)
        x_tr = rng.uniform(-2, 2, 300)
        y_tr = 0.5 * x_tr + rng.normal(0, 0.3, 300)
        x_cal = rng.uniform(-2, 2, 300)
        y_cal = 0.5 * x_cal + rng.normal(0, 0.3, 300)
        x_te = rng.uniform(-2, 2, 500)
        y_te = 0.5 * x_te + rng.normal(0, 0.3, 500)
        sc = SplitConformalRegressor().fit_calibrate(x_tr, y_tr, x_cal, y_cal, alpha=0.1)
        lo, hi = sc.predict_interval(x_te)
        self.assertTrue(np.all(lo <= hi))
        res = evaluate_intervals(x_te, y_te, lo, hi)
        self.assertGreater(res["marginal_coverage"], 0.85)

    def test_cqr_beats_split_on_heteroscedastic_worst_slice(self):
        rng = np.random.default_rng(11)
        def gen(n):
            x = rng.uniform(-2, 2, n)
            return x, np.sin(x) + rng.normal(0, 0.1 + 0.8 * np.abs(x), n)
        x_tr, y_tr = gen(400)
        x_cal, y_cal = gen(300)
        x_te, y_te = gen(800)
        sc = SplitConformalRegressor().fit_calibrate(x_tr, y_tr, x_cal, y_cal, 0.1)
        cqr = ConformalizedQuantileRegressor().fit_calibrate(x_tr, y_tr, x_cal, y_cal, 0.1)
        r_sc = evaluate_intervals(x_te, y_te, *sc.predict_interval(x_te))
        r_cqr = evaluate_intervals(x_te, y_te, *cqr.predict_interval(x_te))
        self.assertGreater(r_cqr["worst_slice_coverage"], r_sc["worst_slice_coverage"])

    def test_bootstrap_runs(self):
        rng = np.random.default_rng(3)
        x = rng.uniform(-1, 1, 200)
        y = 2 * x + rng.normal(0, 0.2, 200)
        rb = ResidualBootstrapRegressor().fit(x, y, 0.1)
        lo, hi = rb.predict_interval(x)
        self.assertTrue(np.all(lo <= hi))


if __name__ == "__main__":
    unittest.main()
