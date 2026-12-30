import unittest, sys, os
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from nls_algos import make_exp_decay_data, make_rosenbrock_nls, run_solver_instrumented

class TestNLSV2(unittest.TestCase):
    def test_zero_noise_exact_recovery_and_wrapped_counts(self):
        res, jac, th = make_exp_decay_data(n=50, noise=0.0, seed=1)
        x0 = th + np.array([0.4, -0.3, 0.2])
        for m in ("gauss_newton", "lm", "trf", "dogbox"):
            out = run_solver_instrumented(m, res, x0, jac_fn=jac)
            self.assertLess(np.linalg.norm(out["x"] - th), 1e-5)
            self.assertGreater(out["res_calls"], 0)

    def test_rosenbrock_convergence(self):
        res, jac, th = make_rosenbrock_nls(scale=10.0)
        for m in ("lm", "trf", "dogbox"):
            out = run_solver_instrumented(m, res, np.array([-1.2, 1.0]), jac_fn=jac)
            self.assertLess(np.linalg.norm(out["x"] - th), 1e-4)

    def test_box_bounds_enforced_by_trf_dogbox(self):
        res, jac, th = make_exp_decay_data(n=40, noise=0.05, seed=2)
        lb, ub = np.array([0.5, 0.5, 0.1]), np.array([3.5, 2.0, 1.0])
        for m in ("trf", "dogbox"):
            out = run_solver_instrumented(m, res, np.array([1.0, 1.0, 0.5]), jac_fn=jac, bounds=(lb, ub))
            self.assertTrue(np.all(out["x"] >= lb - 1e-9))
            self.assertTrue(np.all(out["x"] <= ub + 1e-9))

if __name__ == "__main__":
    unittest.main()
