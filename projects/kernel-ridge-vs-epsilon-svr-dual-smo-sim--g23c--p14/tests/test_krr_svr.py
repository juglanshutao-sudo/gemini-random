import unittest, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from krr_svr import KernelRidgeRegressor, EpsilonSVR
class TestKRRSVR(unittest.TestCase):
    def test_fit_and_sparsity(self):
        rng = np.random.default_rng(0)
        X = np.linspace(-3, 3, 40)[:, None]
        y = np.sin(X[:, 0]) + rng.normal(0, 0.05, size=40)
        krr = KernelRidgeRegressor(alpha=0.05, gamma=0.5).fit(X, y)
        svr = EpsilonSVR(C=5.0, eps=0.1, gamma=0.5).fit(X, y)
        self.assertLess(float(np.sqrt(np.mean((krr.predict(X) - np.sin(X[:, 0])) ** 2))), 0.15)
        self.assertLess(float(np.sqrt(np.mean((svr.predict(X) - np.sin(X[:, 0])) ** 2))), 0.18)
        self.assertLess(svr.support_fraction_, 1.0)
if __name__ == "__main__": unittest.main()
