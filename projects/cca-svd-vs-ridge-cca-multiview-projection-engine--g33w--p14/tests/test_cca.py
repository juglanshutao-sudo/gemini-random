import unittest
from src.cca import RegularizedCCA, make_multiview_dataset


class TestCCA(unittest.TestCase):
    def test_ridge_cca_beats_unregularized_high_dim(self):
        X, Y = make_multiview_dataset(140, 50, 45, seed=11)
        X_tr, Y_tr, X_te, Y_te = X[:70], Y[:70], X[70:], Y[70:]
        raw = RegularizedCCA(2, reg_x=1e-8, reg_y=1e-8).fit(X_tr, Y_tr)
        ridge = RegularizedCCA(2, reg_x=0.5, reg_y=0.5).fit(X_tr, Y_tr)
        self.assertGreater(float(ridge.canonical_correlations(X_te, Y_te).mean()), float(raw.canonical_correlations(X_te, Y_te).mean()))
        self.assertLess(ridge.wilks_lambda(), 0.2)


if __name__ == "__main__":
    unittest.main()
