import itertools
import math
import random
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from matching_algos import hopcroft_karp_matching, kuhn_matching, hungarian_min_cost


class TestMatchingAlgos(unittest.TestCase):
    def test_hopcroft_karp_matches_kuhn_on_random_and_rectangular_bipartite(self):
        rng = random.Random(77)
        for nl, nr in [(50, 50), (35, 60), (60, 35)]:
            adj = [rng.sample(range(nr), rng.randint(0, min(5, nr))) for _ in range(nl)]
            m_hk, _, _ = hopcroft_karp_matching(nl, nr, adj, use_greedy_init=False)
            m_ku, _, _ = kuhn_matching(nl, nr, adj, use_greedy_init=False)
            self.assertEqual(m_hk, m_ku)

    def test_hungarian_matches_bruteforce_and_handles_large_weights(self):
        rng = random.Random(88)
        n = 6
        cost = [[rng.uniform(1.0, 50.0) for _ in range(n)] for _ in range(n)]
        tot, assign = hungarian_min_cost(cost)
        best_bf = min(sum(cost[i][p[i]] for i in range(n)) for p in itertools.permutations(range(n)))
        self.assertAlmostEqual(tot, best_bf, places=8)
        self.assertEqual(len(set(assign)), n)

        # Large finite weights >= 1e20 must not hang (V2 math.inf fix)
        big = [[1e22, 2e22], [2e22, 1e22]]
        btot, bassign = hungarian_min_cost(big)
        self.assertTrue(math.isclose(btot, 2e22, rel_tol=1e-9))
        self.assertEqual(bassign, [0, 1])

    def test_hungarian_rejects_non_square_or_infinite(self):
        with self.assertRaises(ValueError):
            hungarian_min_cost([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]])
        with self.assertRaises(ValueError):
            hungarian_min_cost([[1.0, float("inf")], [2.0, 3.0]])


if __name__ == "__main__":
    unittest.main()
