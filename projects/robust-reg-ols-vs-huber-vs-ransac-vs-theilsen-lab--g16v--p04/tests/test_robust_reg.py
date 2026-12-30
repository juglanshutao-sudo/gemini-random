import sys
from pathlib import Path
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from robust_reg import fit_ols, fit_huber_irls, fit_ransac, fit_theil_sen, generate_robust_regime


class TestRobustReg(unittest.TestCase):
    def test_ransac_survives_bad_leverage_while_ols_and_huber_degrade(self):
        Xtr, ytr, _, _, beta_true, b_true = generate_robust_regime("bad_leverage_20pct", seed=7)
        w_ols, b_ols = fit_ols(Xtr, ytr)
        w_hub, b_hub = fit_huber_irls(Xtr, ytr)
        w_ran, b_ran = fit_ransac(Xtr, ytr, resid_thresh=1.2, seed=7)
        err_ols = float(np.linalg.norm(np.r_[w_ols, b_ols] - np.r_[beta_true, b_true]))
        err_hub = float(np.linalg.norm(np.r_[w_hub, b_hub] - np.r_[beta_true, b_true]))
        err_ran = float(np.linalg.norm(np.r_[w_ran, b_ran] - np.r_[beta_true, b_true]))
        self.assertLess(err_ran, 0.35)
        self.assertLess(err_ran, err_hub)
        self.assertLess(err_ran, err_ols)

    def test_huber_and_theilsen_beat_ols_on_vertical_outliers(self):
        Xtr, ytr, _, _, beta_true, b_true = generate_robust_regime("vertical_y_outliers_25pct", seed=13)
        w_ols, b_ols = fit_ols(Xtr, ytr)
        w_hub, b_hub = fit_huber_irls(Xtr, ytr)
        w_ts, b_ts = fit_theil_sen(Xtr, ytr, seed=13)
        err_ols = float(np.linalg.norm(np.r_[w_ols, b_ols] - np.r_[beta_true, b_true]))
        err_hub = float(np.linalg.norm(np.r_[w_hub, b_hub] - np.r_[beta_true, b_true]))
        err_ts = float(np.linalg.norm(np.r_[w_ts, b_ts] - np.r_[beta_true, b_true]))
        self.assertLess(err_hub, err_ols)
        self.assertLess(err_ts, err_ols)


if __name__ == "__main__":
    unittest.main()
