import unittest
import numpy as np
from src.pls_engine import NIPALSPLS, PCRRegressor, make_collinear_dataset


class TestPLSvsPCR(unittest.TestCase):
    def test_pls_beats_pcr_when_signal_in_low_variance_subspace(self):
        X, y = make_collinear_dataset(200, 30, seed=11)
        X_tr, y_tr, X_te, y_te = X[:140], y[:140], X[140:], y[140:]
        pls = NIPALSPLS(n_components=2).fit(X_tr, y_tr)
        pcr = PCRRegressor(n_components=2).fit(X_tr, y_tr)
        rmse_pls = float(np.sqrt(np.mean((pls.predict(X_te).ravel() - y_te) ** 2)))
        rmse_pcr = float(np.sqrt(np.mean((pcr.predict(X_te).ravel() - y_te) ** 2)))
        self.assertLess(rmse_pls, rmse_pcr)
        vip = pls.vip_scores()
        self.assertEqual(vip.shape, (30,))
        self.assertTrue(np.all(np.isfinite(vip)))


if __name__ == "__main__":
    unittest.main()
