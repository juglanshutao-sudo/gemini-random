import unittest, sys, os
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from krr_svr import KernelRidgeRegressor, EpsilonSVR

class TestKrrSvrV2(unittest.TestCase):
    def test_sum_beta_zero_and_outlier_robustness(self):
        rng = np.random.default_rng(7)
        X = np.linspace(-3, 3, 45)[:, None]
        y_clean = np.sin(X[:, 0])
        y_noisy = y_clean.copy()
        y_noisy[22] += 10.0  # strong outlier
        krr = KernelRidgeRegressor(alpha=0.1, gamma=0.5).fit(X, y_noisy)
        svr = EpsilonSVR(C=3.0, eps=0.1, gamma=0.5, max_iter=1200).fit(X, y_noisy)
        self.assertAlmostEqual(float(np.sum(svr.dual_coef_)), 0.0, places=6)
        self.assertLess(svr.kkt_violation_, 0.02)
        rmse_krr = float(np.sqrt(np.mean((krr.predict(X) - y_clean) ** 2)))
        rmse_svr = float(np.sqrt(np.mean((svr.predict(X) - y_clean) ** 2)))
        self.assertLess(rmse_svr, rmse_krr * 0.5)
        self.assertLess(svr.support_ratio_, 0.95)

if __name__ == "__main__":
    unittest.main()
