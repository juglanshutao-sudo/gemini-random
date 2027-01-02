import random
import unittest
from src.methods import (
    borda_rank,
    build_condorcet_trap_profile,
    condorcet_winner,
    copeland_rank,
    kemeny_exact_dp,
    pairwise_matrix,
    sample_mallows_profile,
    schulze_rank,
    total_kendall_distance,
)


class TestRankAggregation(unittest.TestCase):
    def test_kemeny_beats_or_equals_all_heuristics(self):
        rng = random.Random(42)
        rankings, _ = sample_mallows_profile(7, 51, 0.7, rng)
        d = pairwise_matrix(rankings, 7)
        k_order, k_cost = kemeny_exact_dp(d)
        self.assertEqual(sorted(k_order), list(range(7)))
        self.assertEqual(total_kendall_distance(k_order, d), k_cost)
        for fn in (lambda: borda_rank(rankings, 7), lambda: copeland_rank(d), lambda: schulze_rank(d)):
            order = fn()
            self.assertEqual(sorted(order), list(range(7)))
            self.assertGreaterEqual(total_kendall_distance(order, d), k_cost)

    def test_condorcet_trap_separates_borda_from_condorcet_methods(self):
        rng = random.Random(7)
        rankings = build_condorcet_trap_profile(6, 101, rng)
        d = pairwise_matrix(rankings, 6)
        cw = condorcet_winner(d)
        self.assertEqual(cw, 0)
        self.assertEqual(copeland_rank(d)[0], 0)
        self.assertEqual(schulze_rank(d)[0], 0)
        self.assertEqual(kemeny_exact_dp(d)[0][0], 0)
        self.assertNotEqual(borda_rank(rankings, 6)[0], 0)


if __name__ == "__main__":
    unittest.main()
