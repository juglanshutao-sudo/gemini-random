import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from knapsack_algos import gen_knapsack_instance, knapsack_dp, knapsack_bnb, knapsack_mitm, knapsack_fptas


class TestKnapsack(unittest.TestCase):
    def test_exact_agreement_and_fptas_bound(self):
        for reg in ("uncorrelated", "weakly_corr", "strongly_corr"):
            w, v, cap = gen_knapsack_instance(18, seed=13, regime=reg, max_w=200)
            v_dp = knapsack_dp(w, v, cap)
            v_bnb, ok = knapsack_bnb(w, v, cap)
            v_mitm = knapsack_mitm(w, v, cap)
            v_fptas = knapsack_fptas(w, v, cap, eps=0.1)
            self.assertTrue(ok)
            self.assertEqual(v_dp, v_bnb)
            self.assertEqual(v_dp, v_mitm)
            self.assertGreaterEqual(v_fptas, 0.9 * v_dp)
            self.assertLessEqual(v_fptas, v_dp)


if __name__ == "__main__":
    unittest.main()
