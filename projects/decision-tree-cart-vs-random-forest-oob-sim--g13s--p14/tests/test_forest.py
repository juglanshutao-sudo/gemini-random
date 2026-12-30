import unittest
import numpy as np
from src.forest_sim import CARTClassifier, RandomForestOOB


class TestForestSim(unittest.TestCase):
    def test_rf_beats_or_matches_single_tree_on_noisy_nonlinear(self):
        rng = np.random.default_rng(7)
        X = rng.normal(size=(360, 6))
        y = ((X[:, 0] + X[:, 1] + 0.6 * X[:, 0] * X[:, 1]) > 0).astype(int)
        flip = rng.random(len(y)) < 0.05
        y_noisy = np.where(flip, 1 - y, y)
        X_tr, y_tr, X_te, y_te = X[:260], y_noisy[:260], X[260:], y[260:]
        tree = CARTClassifier(max_depth=10).fit(X_tr, y_tr)
        rf = RandomForestOOB(n_estimators=25, max_depth=10, seed=7).fit(X_tr, y_tr)
        acc_tree = float(np.mean(tree.predict(X_te) == y_te))
        acc_rf = float(np.mean(rf.predict(X_te) == y_te))
        self.assertGreater(rf.oob_score_, 0.72)
        self.assertGreaterEqual(acc_rf, 0.80)
        self.assertGreaterEqual(acc_rf, acc_tree - 0.05)


if __name__ == "__main__":
    unittest.main()
