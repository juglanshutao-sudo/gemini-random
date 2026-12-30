import unittest
import numpy as np
from src.forest_sim import CARTClassifier, RandomForestOOB, permutation_importance


class TestForestSimV2(unittest.TestCase):
    def test_rf_oob_and_permutation_importance(self):
        rng = np.random.default_rng(7)
        X = rng.normal(size=(360, 6))
        y = ((X[:, 0] + X[:, 1] + 0.6 * X[:, 0] * X[:, 1]) > 0).astype(int)
        flip = rng.random(len(y)) < 0.05
        y_noisy = np.where(flip, 1 - y, y)
        X_tr, y_tr, X_te, y_te = X[:260], y_noisy[:260], X[260:], y_noisy[260:]
        rf = RandomForestOOB(n_estimators=25, max_depth=10, seed=7).fit(X_tr, y_tr)
        self.assertGreater(rf.oob_score_, 0.72)
        imp = permutation_importance(rf, X_te, y_te, n_repeats=5, seed=7)
        means = imp["importances_mean"]
        # Features 0 and 1 are true signals; 2..5 are pure noise
        self.assertGreater(min(means[0], means[1]), max(means[2:]))

    def test_multiclass_and_edge_cases(self):
        rng = np.random.default_rng(3)
        X = np.vstack([rng.normal(-3, 0.5, (30, 3)), rng.normal(0, 0.5, (30, 3)), rng.normal(3, 0.5, (30, 3))])
        y = np.array([0] * 30 + [1] * 30 + [2] * 30)
        rf = RandomForestOOB(n_estimators=10, max_depth=4, seed=3).fit(X, y)
        self.assertGreater(float(np.mean(rf.predict(X) == y)), 0.95)
        t0 = CARTClassifier(max_depth=0).fit(X, y)
        self.assertEqual(len(np.unique(t0.predict(X))), 1)


if __name__ == "__main__":
    unittest.main()
