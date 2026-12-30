import os, sys, unittest
import numpy as np
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from imputers import mean_impute, knn_impute, mice_ridge_impute, soft_svd_impute

class TestImputers(unittest.TestCase):
    def test_mice_and_svd_beat_mean_on_low_rank_data(self):
        rng = np.random.default_rng(7)
        X = rng.normal(size=(100, 3)) @ rng.normal(size=(3, 8)) + rng.normal(0, 0.2, size=(100, 8))
        mask = rng.random(X.shape) < 0.2
        mask[0, :] = False
        X_miss = X.copy()
        X_miss[mask] = np.nan
        err_mean = np.sqrt(np.mean((mean_impute(X_miss)[mask] - X[mask]) ** 2))
        err_mice = np.sqrt(np.mean((mice_ridge_impute(X_miss)[mask] - X[mask]) ** 2))
        err_svd = np.sqrt(np.mean((soft_svd_impute(X_miss, rank=3)[mask] - X[mask]) ** 2))
        self.assertLess(err_mice, err_mean * 0.5)
        self.assertLess(err_svd, err_mean * 0.5)

if __name__ == "__main__":
    unittest.main()
