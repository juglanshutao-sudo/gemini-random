import unittest
import sys
import pathlib
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from conformal_uq import (
    SplitConformalRegressor,
    WeightedConformalRegressor,
    ConformalizedQuantileRegressor,
    ResidualBootstrapRegressor,
    finite_sample_quantile,
    evaluate_intervals,
)


class TestConformalUQV2(unittest.TestCase):
    def test_finite_sample_quantile_inf_guard(self):
        self.assertEqual(finite_sample_quantile(np.array([1.0, 2.0]), alpha=0.1), float("inf"))
        with self.assertRaises(ValueError):
            finite_sample_quantile(np.array([1.0]), alpha=1.2)

    def test_weighted_conformal_and_cqr(self):
        rng = np.random.default_rng(11)
        x_tr = rng.uniform(-2, 2, 300)
        y_tr = np.sin(x_tr) + rng.normal(0, 0.15 + 0.7 * np.abs(x_tr), 300)
        x_cal = rng.uniform(-2, 2, 250)
        y_cal = np.sin(x_cal) + rng.normal(0, 0.15 + 0.7 * np.abs(x_cal), 250)
        x_te = rng.uniform(-2, 2, 400)
        y_te = np.sin(x_te) + rng.normal(0, 0.15 + 0.7 * np.abs(x_te), 400)
        wc = WeightedConformalRegressor(lambda z: np.ones_like(z)).fit_calibrate(x_tr, y_tr, x_cal, y_cal, 0.1)
        cqr = ConformalizedQuantileRegressor().fit_calibrate(x_tr, y_tr, x_cal, y_cal, 0.1)
        rb = ResidualBootstrapRegressor(n_boot=30, seed=1).fit(x_tr, y_tr, 0.1)
        for m in (wc, cqr, rb):
            lo, hi = m.predict_interval(x_te)
            self.assertTrue(np.all(lo <= hi))
            res = evaluate_intervals(x_te, y_te, lo, hi)
            self.assertGreater(res["marginal_coverage"], 0.75)


if __name__ == "__main__":
    unittest.main()
