import unittest, sys
import numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from run_benchmark import branin_2d, rosenbrock_4d, ackley_3d, lhs_init, opt_gp_ei, opt_tpe, opt_cmaes, opt_lhs_random

class TestBO(unittest.TestCase):
    def test_all_optimizers_improve_branin(self):
        rng = np.random.default_rng(10)
        X0 = lhs_init(10, 2, rng)
        y0 = [branin_2d(x) for x in X0]
        for fn in (opt_gp_ei, opt_tpe, opt_cmaes, opt_lhs_random):
            h = fn(branin_2d, 2, 50, 0.0, np.random.default_rng(11), X0, y0, y0)
            self.assertEqual(len(h), 50)
            self.assertLessEqual(h[-1], h[0])
        h_gp = opt_gp_ei(branin_2d, 2, 50, 0.0, np.random.default_rng(11), X0, y0, y0)
        self.assertLess(h_gp[-1] - 0.397887, 0.15)

    def test_cmaes_and_tpe_run_on_4d_and_noisy_3d(self):
        rng = np.random.default_rng(20)
        X0 = lhs_init(10, 4, rng)
        y0 = [rosenbrock_4d(x) for x in X0]
        hc = opt_cmaes(rosenbrock_4d, 4, 40, 0.0, np.random.default_rng(21), X0, y0, y0)
        self.assertEqual(len(hc), 40)
        X3 = lhs_init(10, 3, rng)
        y3 = [ackley_3d(x) for x in X3]
        ht = opt_tpe(ackley_3d, 3, 40, 0.15, np.random.default_rng(22), X3, y3, y3)
        self.assertEqual(len(ht), 40)

if __name__ == "__main__":
    unittest.main()
