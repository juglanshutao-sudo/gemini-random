import unittest, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from nls_algos import make_exp_decay_data, run_gauss_newton, run_scipy_nls

class TestNLS(unittest.TestCase):
    def test_exp_decay_recovery(self):
        res, jac, th = make_exp_decay_data(42, noise=0.005)
        x0 = np.array([2.0, 0.9, 0.1])
        for out in (run_gauss_newton(res, jac, x0), run_scipy_nls("lm", res, jac, x0), run_scipy_nls("trf", res, jac, x0), run_scipy_nls("dogbox", res, jac, x0)):
            self.assertLess(float(np.linalg.norm(out["x"] - th)), 0.08)

if __name__ == "__main__":
    unittest.main()
