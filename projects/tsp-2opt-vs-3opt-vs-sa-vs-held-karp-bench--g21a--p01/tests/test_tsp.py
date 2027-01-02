import itertools, sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from tsp_algos import (
    distance_matrix, held_karp_exact, mst_2approx, tour_length, tsp_2opt, tsp_or_opt, tsp_simulated_annealing
)


def brute_force_tsp(D):
    n = D.shape[0]
    return min(tour_length(D, [0] + list(p)) for p in itertools.permutations(range(1, n)))


class TestTSP(unittest.TestCase):
    def test_exact_matches_bruteforce_and_edge_cases(self):
        self.assertEqual(held_karp_exact(np.zeros((0, 0)))[0], 0.0)
        self.assertEqual(held_karp_exact(np.zeros((1, 1)))[0], 0.0)
        with self.assertRaises(ValueError):
            held_karp_exact(np.zeros((19, 19)))
        for seed in (1, 7, 19):
            D = distance_matrix(np.random.default_rng(seed).random((6, 2)))
            hk, tour = held_karp_exact(D)
            self.assertAlmostEqual(hk, brute_force_tsp(D), places=10)
            self.assertEqual(sorted(tour), list(range(6)))

    def test_heuristics_valid_permutations_and_lengths(self):
        D = distance_matrix(np.random.default_rng(7).random((11, 2)))
        opt, _ = held_karp_exact(D)
        for fn in (mst_2approx, tsp_2opt, tsp_or_opt, lambda d: tsp_simulated_annealing(d, seed=7)):
            val, tour = fn(D)
            self.assertEqual(sorted(tour), list(range(11)))
            self.assertAlmostEqual(val, tour_length(D, tour), places=10)
            self.assertGreaterEqual(val + 1e-9, opt)
            self.assertLessEqual(val, 2.0 * opt + 1e-9)


if __name__ == "__main__":
    unittest.main()
