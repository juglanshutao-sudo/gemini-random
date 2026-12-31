import unittest
import numpy as np
from src.pls_engine import NIPALSPLS, PCRRegressor, cross_val_rmse, make_collinear_dataset


class TestPLSvsPCR(unittest.TestCase):
    def test_pls_beats_pcr_and_preserves_1d_shape(self):
        X, y = make_collinear_dataset(200, 30, seed=11)
        X_tr, y_tr, X_te, y_te = X[:140], y[:140], X[140:], y[140:]
        pls2 = NIPALSPLS(n_components=2).fit(X_tr, y_tr)
        pcr2 = PCRRegressor(n_components=2).fit(X_tr, y_tr)
        pred_pls = pls2.predict(X_te)
        self.assertEqual(pred_pls.shape, y_te.shape)
        self.assertLess(np.mean((pred_pls - y_te) ** 2), np.mean((pcr2.predict(X_te) - y_te) ** 2))
        self.assertGreater(pls2.score(X_te, y_te), 0.45)
        self.assertLess(cross_val_rmse(NIPALSPLS, X, y, 2), cross_val_rmse(PCRRegressor, X, y, 2))
        pls5 = NIPALSPLS(n_components=5).fit(X_tr, y_tr)
        self.assertGreater(pls5.score(X_te, y_te), 0.98)

    def test_pls2_zero_first_target_column(self):
        X, y = make_collinear_dataset(120, 20, seed=3)
        Y2 = np.column_stack([np.zeros_like(y), y])
        pls = NIPALSPLS(n_components=2, scale=True).fit(X, Y2)
        pred = pls.predict(X)
        self.assertEqual(pred.shape, Y2.shape)
        self.assertGreater(np.linalg.norm(pls.coef_[:, 1]), 0.1)


if __name__ == "__main__":
    unittest.main()
