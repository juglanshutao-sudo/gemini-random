import unittest
import numpy as np
from src.opt_solvers import PROBLEMS, SOLVERS


class TestGlobalOpt(unittest.TestCase):
    def test_ackley_2d_convergence_and_strict_budget(self):
        fn, lo, hi = PROBLEMS["Ackley"]
        for name, sfn in SOLVERS.items():
            best, trace, fe_used = sfn(fn, 2, lo, hi, 1500, 7)
            self.assertGreater(len(trace), 0)
            self.assertLessEqual(fe_used, 1500, name)
            self.assertLess(best, 1.5, f"{name} failed to descend on 2D Ackley")
            # Tiny budget < pop_size must never exceed budget
            _, _, fe_small = sfn(fn, 4, lo, hi, 5, 7)
            self.assertLessEqual(fe_small, 5, f"{name} exceeded small budget")

    def test_known_minima(self):
        self.assertAlmostEqual(PROBLEMS["Rastrigin"][0](np.zeros(4)), 0.0)
        self.assertAlmostEqual(PROBLEMS["Rosenbrock"][0](np.ones(4)), 0.0)
        self.assertAlmostEqual(PROBLEMS["Griewank"][0](np.zeros(4)), 0.0)


if __name__ == "__main__":
    unittest.main()
