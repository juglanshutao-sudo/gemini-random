import unittest
import sys
import numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from run_benchmark import branin_2d, lhs_init, opt_gp_ei, opt_sobol_like

class TestBO(unittest.TestCase):
    def test_gp_ei_improves_branin(self):
        rng = np.random.default_rng(10)
        X0 = lhs_init(8, 2, rng)
        y0 = [branin_2d(x) for x in X0]
        h_gp = opt_gp_ei(branin_2d, 2, 40, 0.0, np.random.default_rng(11), X0, y0, y0)
        self.assertLess(h_gp[-1] - 0.397887, 0.25)
        self.assertLessEqual(h_gp[-1], h_gp[0])

if __name__ == "__main__":
    unittest.main()
