import unittest
import numpy as np
from src.benchmark import (
    generate_random_instance, generate_chvatal_adversarial,
    solve_greedy_chvatal, solve_lp_rounding, solve_primal_dual, solve_exact_bnb, verify_cover
)


class TestSetCoverBenchmark(unittest.TestCase):
    def test_chvatal_adversarial_exact_beats_greedy(self):
        n_elem, sets, costs = generate_chvatal_adversarial(12)
        g_sol, g_cost = solve_greedy_chvatal(n_elem, sets, costs)
        o_sol, o_cost, _ = solve_exact_bnb(n_elem, sets, costs)
        self.assertTrue(verify_cover(n_elem, sets, g_sol))
        self.assertTrue(verify_cover(n_elem, sets, o_sol))
        self.assertAlmostEqual(o_cost, 1.005, places=3)
        self.assertGreater(g_cost / o_cost, 2.5)

    def test_random_instance_all_valid_and_bounded(self):
        rng = np.random.default_rng(99)
        n_elem, sets, costs = generate_random_instance(18, 24, 0.25, rng)
        o_sol, o_cost, _ = solve_exact_bnb(n_elem, sets, costs)
        for fn in [
            lambda: solve_greedy_chvatal(n_elem, sets, costs),
            lambda: solve_lp_rounding(n_elem, sets, costs, seed=99),
            lambda: solve_primal_dual(n_elem, sets, costs),
        ]:
            sol, cost = fn()
            self.assertTrue(verify_cover(n_elem, sets, sol))
            self.assertGreaterEqual(cost, o_cost - 1e-6)


if __name__ == "__main__":
    unittest.main()
