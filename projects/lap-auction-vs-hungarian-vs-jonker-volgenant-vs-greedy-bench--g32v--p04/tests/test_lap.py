import unittest
import numpy as np
from src.lap_solvers import (
    solve_greedy, solve_auction, solve_hungarian, solve_lapjv,
    cost_uniform, cost_euclidean_2d, cost_near_tied_int,
)


class TestLAPSolvers(unittest.TestCase):
    def test_exact_solvers_agree_across_regimes(self):
        for builder in (cost_uniform, cost_euclidean_2d, cost_near_tied_int):
            C = builder(24, 99)
            h = solve_hungarian(C)
            jv = solve_lapjv(C)
            auc = solve_auction(C)
            gr = solve_greedy(C)
            self.assertTrue(h.valid_bijection and jv.valid_bijection and auc.valid_bijection and gr.valid_bijection)
            self.assertAlmostEqual(h.total_cost, jv.total_cost, places=6)
            self.assertLessEqual(auc.total_cost, h.total_cost * 1.005)
            self.assertGreaterEqual(gr.total_cost, h.total_cost - 1e-6)

    def test_edge_cases_n1_fractional_negative_constant(self):
        for C in [
            np.array([[42.0]]),
            np.full((6, 6), 5.0),
            np.random.default_rng(7).uniform(-100.0, -1.0, size=(10, 10)),
            np.random.default_rng(8).uniform(0.0, 1e-6, size=(10, 10)),
        ]:
            h = solve_hungarian(C)
            jv = solve_lapjv(C)
            auc = solve_auction(C)
            self.assertAlmostEqual(h.total_cost, jv.total_cost, places=9)
            self.assertTrue(auc.valid_bijection)
            self.assertAlmostEqual(auc.total_cost, h.total_cost, delta=max(abs(h.total_cost) * 0.01, 1e-9))


if __name__ == "__main__":
    unittest.main()
