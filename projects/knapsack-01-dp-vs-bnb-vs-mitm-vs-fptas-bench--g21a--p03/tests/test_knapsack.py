import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from knapsack_algos import (
    generate_pisinger_instance, knapsack_bnb, knapsack_dp, knapsack_fptas, knapsack_mitm
)


class TestKnapsack(unittest.TestCase):
    def test_exact_solvers_agree(self):
        for regime in ("uncorrelated", "weakly_corr", "strongly_corr", "subset_sum"):
            w, v, c = generate_pisinger_instance(18, regime, max_w=200, seed=13)
            dp = knapsack_dp(w, v, c)
            bnb, ok = knapsack_bnb(w, v, c)
            mitm = knapsack_mitm(w, v, c)
            self.assertTrue(ok)
            self.assertEqual(dp, bnb)
            self.assertEqual(dp, mitm)

    def test_fptas_infeasible_heavy_item_bug_fixed(self):
        # Previously returned 0 because infeasible w=100, v=1000 inflated v_max
        self.assertEqual(knapsack_fptas([100, 5], [1000, 10], cap=10, eps=0.1), 10)
        self.assertEqual(knapsack_fptas([], [], cap=10, eps=0.1), 0)
        self.assertEqual(knapsack_fptas([5, 5], [10, 20], cap=0, eps=0.1), 0)
        for eps in (0.5, 0.2, 0.05):
            w, v, c = generate_pisinger_instance(18, "strongly_corr", max_w=200, seed=17)
            opt = knapsack_dp(w, v, c)
            approx = knapsack_fptas(w, v, c, eps=eps)
            self.assertGreaterEqual(approx, (1.0 - eps) * opt - 1e-9)
            self.assertLessEqual(approx, opt)


if __name__ == "__main__":
    unittest.main()
