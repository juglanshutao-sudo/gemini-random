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
    project_simplex,
    projected_gradient_descent,
)


class TestSimplexOpt(unittest.TestCase):
    def test_all_four_agree(self):
        Q, c = make_simplex_qp(25, cond=20.0, seed=7)
        L = float(np.linalg.norm(Q, 2))
        x1, o1, _, _ = frank_wolfe(Q, c, max_iter=1500, tol=1e-8)
        x2, o2, _, _ = away_step_frank_wolfe(Q, c, max_iter=1500, tol=1e-8)
        x3, o3, _, _ = pairwise_frank_wolfe(Q, c, max_iter=1500, tol=1e-8)
        x4, o4, _, _ = projected_gradient_descent(Q, c, max_iter=1500, tol=1e-8, L=L)
        for o in (o2, o3, o4):
            self.assertAlmostEqual(o, o2, places=5)
        self.assertLess(abs(o1 - o2), 2e-3)
        for x in (x1, x2, x3, x4):
            self.assertAlmostEqual(float(np.sum(x)), 1.0, places=6)
            self.assertTrue(np.all(x >= -1e-9))

    def test_1d_simplex_and_empty_projection(self):
        Q = np.array([[2.0]])
        c = np.array([1.0])
        for fn in (frank_wolfe, away_step_frank_wolfe, pairwise_frank_wolfe, projected_gradient_descent):
            x, obj, it, gap = fn(Q, c, max_iter=10, tol=1e-8)
            self.assertAlmostEqual(float(x[0]), 1.0, places=9)
            self.assertGreaterEqual(gap, 0.0)
        with self.assertRaises(ValueError):
            project_simplex(np.array([]))

    def test_ill_conditioned_pfw_simplex_conservation(self):
        Q, c = make_simplex_qp(30, cond=1000.0, seed=19)
        x, _, _, _ = pairwise_frank_wolfe(Q, c, max_iter=2000, tol=1e-7)
        self.assertAlmostEqual(float(np.sum(x)), 1.0, places=10)
        self.assertTrue(np.all(x >= 0.0))


if __name__ == "__main__":
    unittest.main()
