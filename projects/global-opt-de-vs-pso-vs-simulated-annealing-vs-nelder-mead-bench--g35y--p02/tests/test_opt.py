import unittest
from src.opt_solvers import PROBLEMS, SOLVERS


class TestGlobalOpt(unittest.TestCase):
    def test_ackley_2d_convergence(self):
        fn, lo, hi = PROBLEMS["Ackley"]
        for name, sfn in SOLVERS.items():
            best, trace = sfn(fn, 2, lo, hi, 1500, 7)
            self.assertGreater(len(trace), 0)
            self.assertLess(best, 1.5, f"{name} failed to descend on 2D Ackley")


if __name__ == "__main__":
    unittest.main()
