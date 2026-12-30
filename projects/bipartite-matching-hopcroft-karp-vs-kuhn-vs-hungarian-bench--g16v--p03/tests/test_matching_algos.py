import sys
from pathlib import Path
import random
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from matching_algos import hopcroft_karp_matching, kuhn_matching, hungarian_min_cost, verify_matching


class TestMatchingAlgos(unittest.TestCase):
    def test_hopcroft_karp_matches_kuhn_on_random_bipartite(self):
        rng = random.Random(42)
        for _ in range(15):
            n = 30
            adj = [sorted(set(rng.randrange(n) for _ in range(4))) for _ in range(n)]
            m1, p1 = hopcroft_karp_matching(n, n, adj)
            m2, p2 = kuhn_matching(n, n, adj)
            self.assertEqual(m1, m2)
            self.assertEqual(verify_matching(n, n, adj, p1), m1)
            self.assertEqual(verify_matching(n, n, adj, p2), m2)

    def test_hungarian_matches_bruteforce_small_assignment(self):
        from itertools import permutations
        cost = [
            [9.0, 2.0, 7.0, 8.0],
            [6.0, 4.0, 3.0, 7.0],
            [5.0, 8.0, 1.0, 8.0],
            [7.0, 6.0, 9.0, 4.0],
        ]
        tot, assign = hungarian_min_cost(cost)
        bf = min(sum(cost[i][p[i]] for i in range(4)) for p in permutations(range(4)))
        self.assertAlmostEqual(tot, bf, places=9)
        self.assertEqual(sorted(assign), [0, 1, 2, 3])


if __name__ == "__main__":
    unittest.main()
