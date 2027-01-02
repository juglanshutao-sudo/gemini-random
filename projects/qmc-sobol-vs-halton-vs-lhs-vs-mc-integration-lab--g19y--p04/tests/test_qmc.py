import sys, unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from qmc_lab import eval_integrand, sample_points


class TestQMCV2(unittest.TestCase):
    def test_sobol_beats_mc_and_guards(self):
        mc_errs, sob_errs = [], []
        for r in range(8):
            X_mc = sample_points("PRNG MC", 1024, 5, 100 + r)
            X_sob = sample_points("Sobol (Owen)", 1024, 5, 100 + r)
            self.assertTrue(np.all((X_sob >= 0.0) & (X_sob < 1.0)))
            v_mc, ex = eval_integrand("smooth_prod_d5", X_mc)
            v_sob, _ = eval_integrand("smooth_prod_d5", X_sob)
            mc_errs.append(abs(float(np.mean(v_mc)) - ex))
            sob_errs.append(abs(float(np.mean(v_sob)) - ex))
        self.assertLess(float(np.mean(sob_errs)), float(np.mean(mc_errs)) * 0.4)
        with self.assertRaises(ValueError):
            sample_points("Sobol (Owen)", 100, 5, 1)
        with self.assertRaises(ValueError):
            sample_points("PRNG MC", 0, 5, 1)


if __name__ == "__main__":
    unittest.main()
