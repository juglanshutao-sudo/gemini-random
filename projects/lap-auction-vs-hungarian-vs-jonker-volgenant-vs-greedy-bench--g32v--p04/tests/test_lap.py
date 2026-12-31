import unittest
from src.lap_solvers import (
    solve_greedy, solve_auction, solve_hungarian, solve_lapjv,
    cost_uniform, cost_euclidean_2d, cost_near_tied_int,
)


class TestLAPSolvers(unittest.TestCase):
    def test_exact_solvers_agree(self):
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


if __name__ == "__main__":
    unittest.main()
