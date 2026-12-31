import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from simplex_opt import (
    away_step_frank_wolfe,
    frank_wolfe,
    make_simplex_qp,
    pairwise_frank_wolfe,
    projected_gradient_descent,
)


class TestSimplexOpt(unittest.TestCase):
    def test_all_four_agree(self):
        Q, c = make_simplex_qp(25, cond=20.0, seed=7)
        x1, o1, _, _ = frank_wolfe(Q, c, max_iter=1500, tol=1e-8)
        x2, o2, _, _ = away_step_frank_wolfe(Q, c, max_iter=1500, tol=1e-8)
        x3, o3, _, _ = pairwise_frank_wolfe(Q, c, max_iter=1500, tol=1e-8)
        x4, o4, _, _ = projected_gradient_descent(Q, c, max_iter=1500, tol=1e-8)
        # Linear-rate methods (AFW, PFW, PGD) agree tightly; vanilla FW has O(1/t) zig-zagging
        for o in (o2, o3, o4):
            self.assertAlmostEqual(o, o2, places=5)
        self.assertLess(abs(o1 - o2), 2e-3)
        for x in (x1, x2, x3, x4):
            self.assertAlmostEqual(float(np.sum(x)), 1.0, places=6)
            self.assertTrue(np.all(x >= -1e-9))


if __name__ == "__main__":
    unittest.main()
