import unittest, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from dfo_bench import rosenbrock, sphere_true, sphere_noisy, run_dfo_solver

class TestDFOV2(unittest.TestCase):
    def test_rosenbrock_and_strict_budget(self):
        for m in ("Nelder-Mead", "Powell", "COBYLA", "Diff-Evol"):
            out = run_dfo_solver(m, rosenbrock, rosenbrock, dim=2, maxfev=1200, seed=1)
            self.assertLess(out["true_fun"], 1.0)
            self.assertLessEqual(out["fev"], 1250)

    def test_noisy_sphere_evaluates_noiseless_nonnegative(self):
        rng = np.random.default_rng(7)
        out = run_dfo_solver("Powell", lambda x: sphere_noisy(x, 1e-2, rng), sphere_true, dim=4, maxfev=1000, seed=3)
        self.assertGreaterEqual(out["true_fun"], 0.0)

if __name__ == "__main__":
    unittest.main()
