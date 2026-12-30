import os, sys, unittest
import numpy as np
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from imputers import mean_impute, knn_impute, mice_ridge_impute, soft_svd_impute

class TestImputers(unittest.TestCase):
    def test_low_rank_and_edge_cases(self):
        rng = np.random.default_rng(7)
        X = rng.normal(size=(100, 3)) @ rng.normal(size=(3, 8)) + rng.normal(0, 0.2, size=(100, 8))
        mask = rng.random(X.shape) < 0.2
        mask[0, :] = False
        X_miss = X.copy(); X_miss[mask] = np.nan
        err_mean = np.sqrt(np.mean((mean_impute(X_miss)[mask] - X[mask]) ** 2))
        for fn in (knn_impute, mice_ridge_impute, soft_svd_impute):
            imp = fn(X_miss)
            self.assertFalse(np.any(np.isnan(imp)))
            self.assertTrue(np.allclose(imp[~mask], X[~mask]))
            self.assertLess(np.sqrt(np.mean((imp[mask] - X[mask]) ** 2)), err_mean * 0.7)
        # Disjoint rows & all-NaN column must not crash or return NaN
        X_edge = np.array([[1.0, np.nan, np.nan], [np.nan, 2.0, np.nan], [3.0, 4.0, np.nan]])
        for fn in (mean_impute, knn_impute, mice_ridge_impute, soft_svd_impute):
            self.assertFalse(np.any(np.isnan(fn(X_edge))))

if __name__ == "__main__":
    unittest.main()
